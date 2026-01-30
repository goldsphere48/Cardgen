import typer

app = typer.Typer()


@app.command()
def render(
    template: str = typer.Option(..., help="path to template"),
    data: str = typer.Option(..., help="path to data set"),
    output: str = typer.Option("output/", help="output path"),
) -> None:
    typer.echo(f"Render: template={template}, data={data}, output={output}")


if __name__ == "__main__":
    app()
