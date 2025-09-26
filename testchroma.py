import os
import argparse
import chromadb
import math
import sys
from typing import List, Optional
from rich import print as rprint
from rich.console import Console
from rich.markup import escape
from rich.table import Table

CHROMA_PERSIST_DIR = os.getenv("CHROMA_PATH", ".chromadb")
DEFAULT_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "test_collection")

parser = argparse.ArgumentParser(description="Preview ChromaDB collection contents (docs, metadata, embeddings)")
parser.add_argument("--path", default=CHROMA_PERSIST_DIR, help="Chroma persist dir (default from CHROMA_PATH)")
parser.add_argument("--collection", default=DEFAULT_COLLECTION_NAME, help="Collection name (default from CHROMA_COLLECTION). If not found, will list available collections.")
parser.add_argument("--limit", type=int, default=100, help="Number of docs to preview")
parser.add_argument("--head", type=int, default=8, help="How many leading embedding components to show per item")
parser.add_argument("--show-index", type=int, default=5, help="Additionally display embeddings[INDEX] (default 5)")
parser.add_argument("--list-only", action="store_true", help="Only list available collections and exit")
args = parser.parse_args()

client = chromadb.PersistentClient(path=args.path)

# List all collections first
try:
    collections = client.list_collections()
    avail_names = [c.name for c in collections]
except Exception as e:
    rprint(f"[red]Error accessing ChromaDB at path '{args.path}': {e}[/red]")
    sys.exit(1)

def list_collections_detailed():
    """Display available collections with detailed information"""
    console = Console()
    
    if not collections:
        rprint("[yellow]No collections found in the database.[/yellow]")
        return
    
    # Create a table for better display
    table = Table(title="Available ChromaDB Collections")
    table.add_column("Collection Name", style="cyan", no_wrap=True)
    table.add_column("Document Count", style="green", justify="right")
    table.add_column("Metadata", style="yellow")
    
    for collection in collections:
        try:
            # Get collection to check document count
            coll = client.get_collection(collection.name)
            count = coll.count()
            
            # Get a sample to check metadata structure
            sample = coll.get(limit=1, include=["metadatas"])
            metadata_keys = []
            if sample.get("metadatas") and sample["metadatas"]:
                metadata_keys = list(sample["metadatas"][0].keys()) if sample["metadatas"][0] else []
            
            metadata_info = ", ".join(metadata_keys[:3])  # Show first 3 metadata keys
            if len(metadata_keys) > 3:
                metadata_info += f" (+{len(metadata_keys) - 3} more)"
            if not metadata_keys:
                metadata_info = "No metadata"
                
            table.add_row(collection.name, str(count), metadata_info)
            
        except Exception as e:
            table.add_row(collection.name, "Error", f"Could not access: {str(e)[:30]}...")
    
    console.print(table)
    
    # Show usage examples
    rprint("\n[bold]Usage Examples:[/bold]")
    for name in avail_names[:3]:  # Show examples for first 3 collections
        rprint(f"  [dim]python {sys.argv[0]} --collection {name}[/dim]")
    
    if len(avail_names) > 3:
        rprint(f"  [dim]... and {len(avail_names) - 3} more collections[/dim]")

def list_collections_simple():
    """Simple list of collection names"""
    rprint("\n[bold]Available ChromaDB collections:[/bold]")
    for i, collection in enumerate(collections, 1):
        rprint(f"  {i}. [cyan]{collection.name}[/cyan]")
    
    rprint(f"\n[dim]Total: {len(collections)} collections[/dim]")

# Handle list-only mode
if args.list_only:
    list_collections_detailed()
    sys.exit(0)

# Check if requested collection exists
if args.collection not in avail_names:
    rprint(f"[red]Error: Collection '{args.collection}' not found![/red]")
    rprint(f"[yellow]Available collections: {', '.join(avail_names)}[/yellow]")
    
    # Ask user if they want to see detailed list
    rprint("\n[bold]Would you like to see detailed collection information?[/bold]")
    rprint("[dim]Run with --list-only flag for detailed view[/dim]")
    
    # Show simple list
    list_collections_simple()
    
    # Show usage examples
    rprint("\n[bold]Usage Examples:[/bold]")
    for name in avail_names[:3]:
        rprint(f"  [dim]python {sys.argv[0]} --collection {name}[/dim]")
    
    sys.exit(1)

# Collection exists, proceed with preview
collection = client.get_collection(args.collection)

# Show collection info
rprint(f"[bold green]Previewing collection: [cyan]{args.collection}[/cyan][/bold green]")
rprint(f"[dim]Path: {args.path}[/dim]")

# --- Fetch preview including embeddings ---
try:
    results = collection.get(include=["documents", "metadatas", "embeddings"], limit=args.limit)
except Exception as e:
    rprint(f"[red]Error fetching data from collection: {e}[/red]")
    sys.exit(1)

console = Console()

def highlight_metadata(meta: Optional[dict]):
    if not meta:
        console.print("[dim]No metadata.[/dim]")
        return
    for k, v in meta.items():
        if "template" in k.lower():
            console.print(f"[cyan]{k}[/cyan]: {escape(str(v))}")
        else:
            console.print(f"[cyan]{k}[/cyan]: [bold green]{escape(str(v))}[/bold green]")

def norm2(vec: List[float]) -> float:
    # simple L2 without numpy dependency
    return math.sqrt(sum((float(x) if x is not None else 0.0) ** 2 for x in vec))

ids   = results.get("ids") or []
docs  = results.get("documents") or []
metas = results.get("metadatas") or []
embs  = results.get("embeddings")
if embs is None:
    embs = []

if not ids and not docs and not metas and not embs:
    rprint("[yellow]No records returned. Collection may be empty.[/yellow]")
    rprint(f"[dim]Collection '{args.collection}' exists but contains no documents.[/dim]")
    sys.exit(0)

N = max(len(ids), len(docs), len(metas), len(embs))
rprint(f"[bold]Found {N} documents (showing up to {args.limit})[/bold]")

for i in range(N):
    _id  = ids[i]  if i < len(ids)  else None
    doc  = docs[i] if i < len(docs) else ""
    meta = metas[i] if i < len(metas) else {}
    emb  = embs[i] if i < len(embs) else None

    title = f"Doc {i+1}"
    if _id:
        title += f" [dim](id={escape(str(_id))})[/dim]"
    rprint(f"[bold blue]{title}:[/bold blue] {escape((doc or '')[:2000])}")

    console.print("[bold yellow]Metadata:[/bold yellow]")
    highlight_metadata(meta)

    console.print("[bold magenta]Embedding:[/bold magenta]")
    if emb is None or len(emb) == 0:
        console.print("[dim]No embedding stored.[/dim]")
    else:
        # emb may be a numpy array; len() and slicing still work
        dim = len(emb)
        head_n = max(0, min(args.head, dim))
        head_vals = [round(float(x), 6) for x in emb[:head_n]]
        idx = args.show_index
        idx_msg = f"[dim]embeddings[{idx}] out of range for dim {dim}[/dim]"
        if 0 <= idx < dim:
            idx_val = round(float(emb[idx]), 6)
            idx_msg = f"embeddings[{idx}]: [bold cyan]{idx_val}[/bold cyan]"

        console.print(f"dim: [green]{dim}[/green], L2 norm: [green]{round(norm2(emb), 6)}[/green]")
        console.print(f"v[:{head_n}]: {head_vals}")
        console.print(idx_msg)

    rprint("-" * 60)
