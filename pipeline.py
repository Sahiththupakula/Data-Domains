"""
pipeline.py — Orchestrates the full RFP processing flow.
parse → embed → query → summarize → save → notify
"""

import os
import time
from pathlib import Path
from rich.console import Console
from rich.panel import Panel

import parser as rfp_parser
import vector_store
import summarizer as rfp_summarizer
from summarizer import RFP_QUESTIONS
import registry as rfp_registry
import notifier

console = Console()


def run(filepath: str, cfg: dict, reg: rfp_registry.Registry):
    """
    Process a single RFP PDF file end-to-end.
    Returns path to the generated summary, or None on failure.
    """
    filepath = os.path.abspath(filepath)
    rfp_name = Path(filepath).stem
    output_dir = os.path.abspath(cfg.get("output_dir", "./summaries"))
    zvec_store_path = os.path.abspath(cfg.get("zvec_store_path", "./zvec_store"))
    top_k = cfg.get("top_k", 5)

    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(zvec_store_path, exist_ok=True)

    # ── Deduplication check ───────────────────────────────────
    if reg.is_processed(filepath):
        console.print(f"[yellow]⏭  Already processed — skipping:[/yellow] {rfp_name}")
        return None

    console.print(Panel(f"[bold cyan]🔍 Processing: {rfp_name}[/bold cyan]", expand=False))
    start_time = time.time()

    # ── Step 1: Parse PDF ─────────────────────────────────────
    console.print("[bold]Step 1/4:[/bold] Parsing PDF...")
    chunks = rfp_parser.parse_pdf(
        filepath,
        chunk_size=cfg.get("chunk_size", 2000),
        overlap=cfg.get("chunk_overlap", 200),
    )
    if not chunks:
        console.print(f"[red]✗ No text extracted from {rfp_name}. Skipping.[/red]")
        return None

    # ── Step 2: Embed into Zvec ───────────────────────────────
    console.print("[bold]Step 2/4:[/bold] Embedding chunks into Zvec...")
    # Use a safe collection name (alphanumeric + underscore)
    safe_name = "rfp_" + "".join(c if c.isalnum() else "_" for c in rfp_name)[:50]
    collection = vector_store.create_collection(zvec_store_path, safe_name)
    vector_store.insert_chunks(collection, chunks)

    # ── Step 3: RAG Query — answer each question ──────────────
    console.print(f"[bold]Step 3/4:[/bold] Querying Zvec + calling LLM ({cfg.get('llm_provider', 'ollama')})...")
    qa_results = {}
    for key, question in RFP_QUESTIONS:
        context_chunks = vector_store.query_collection(collection, question, top_k=top_k)
        answer = rfp_summarizer.answer_question(question, context_chunks, cfg)
        qa_results[key] = answer
        console.print(f"  [dim]✓ {key}[/dim]")

    # ── Step 4: Generate & save summary ──────────────────────
    console.print("[bold]Step 4/4:[/bold] Generating executive summary...")
    summary_md = rfp_summarizer.generate_executive_summary(rfp_name, qa_results, cfg)

    summary_filename = f"{rfp_name}_summary.md"
    summary_path = os.path.join(output_dir, summary_filename)
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(summary_md)

    elapsed = time.time() - start_time

    # ── Mark processed ────────────────────────────────────────
    reg.mark_processed(filepath, summary_path)

    console.print(
        Panel(
            f"[bold green]✅ Done in {elapsed:.1f}s[/bold green]\n"
            f"[dim]Summary saved → {summary_path}[/dim]",
            expand=False,
        )
    )

    # ── Notify ────────────────────────────────────────────────
    notifier.notify(
        title=f"RFP Summary Ready: {rfp_name}",
        message=f"Saved to {summary_filename}",
        cfg=cfg,
    )

    return summary_path
