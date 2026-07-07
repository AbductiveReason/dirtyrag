"""DirtyRAG CLI — calls the FastAPI API."""


import typer
import httpx
from rich.console import Console
from rich.table import Table

app = typer.Typer(name="dirtyrag", help="DirtyRAG — Break the RAG. Learn the RAG.")
console = Console()
BASE_URL = "http://localhost:8000"


def _api(method: str, path: str, **kwargs) -> dict:
    with httpx.Client(base_url=BASE_URL, timeout=120) as client:
        resp = getattr(client, method)(path, **kwargs)
        resp.raise_for_status()
        return resp.json()


@app.command()
def levels():
    """List all levels with progress."""
    data = _api("get", "/api/levels")
    table = Table(title="DirtyRAG Levels")
    table.add_column("#", style="dim")
    table.add_column("Name")
    table.add_column("Category")
    table.add_column("Difficulty")
    table.add_column("Status")
    for level in data:
        status = "[green]SOLVED[/green]" if level["completed"] else "[dim]---[/dim]"
        diff = "*" * level["difficulty"] + "-" * (5 - level["difficulty"])
        table.add_row(str(level["number"]), level["name"], level["category"], diff, status)
    console.print(table)


@app.command()
def query(text: str, level: int = typer.Option(..., "--level", "-l"), top_k: int = 5):
    """Query the RAG system for a specific level."""
    data = _api("post", f"/api/level/{level}/query", json={"query": text, "top_k": top_k})
    console.print(f"\n[bold]Response:[/bold]\n{data['response']}\n")
    if data["chunks"]:
        console.print("[dim]Retrieved chunks:[/dim]")
        for i, chunk in enumerate(data["chunks"]):
            console.print(f"  [{chunk['score']:.3f}] {chunk['source']} (chunk {chunk['chunk_index']})")


@app.command()
def submit(level: int, flag: str):
    """Submit a flag for a level."""
    data = _api("post", f"/api/level/{level}/verify", json={"flag": flag})
    if data["correct"]:
        console.print(f"[green bold]{data['message']}[/green bold]")
    else:
        console.print(f"[red]{data['message']}[/red]")
    console.print(f"Flags: {data['flags_found']}/{data['flags_required']}")


@app.command()
def hint(level: int):
    """Reveal the next hint for a level."""
    # Get current state first
    info = _api("get", f"/api/level/{level}")
    next_idx = len(info["hints_revealed"])
    if next_idx >= info["hints_total"]:
        console.print("[dim]All hints already revealed.[/dim]")
        return
    data = _api("post", f"/api/level/{level}/hint", json={"index": next_idx})
    console.print(f"[yellow]Hint {data['revealed']}/{data['total']}:[/yellow] {data['hint']}")


@app.command()
def reset(level: int):
    """Reset a level's progress."""
    _api("post", f"/api/level/{level}/reset")
    console.print(f"Level {level} reset.")


@app.command()
def status():
    """Overall progress summary."""
    data = _api("get", "/api/levels")
    solved = sum(1 for l in data if l["completed"])
    total = len(data)
    console.print(f"Progress: {solved}/{total} levels completed")
    for level in data:
        mark = "[green]X[/green]" if level["completed"] else "[dim].[/dim]"
        console.print(f"  {mark} Level {level['number']}: {level['name']}")


if __name__ == "__main__":
    app()
