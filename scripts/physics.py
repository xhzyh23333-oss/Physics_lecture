import typer
from scripts.commands.scrape import app as scrape_app
from scripts.commands.curate import app as curate_app
from scripts.commands.new_problem import app as new_problem_app
from scripts.commands.gen_script import app as gen_script_app
from scripts.commands.edit_script import app as edit_script_app
from scripts.commands.gen_manim import app as gen_manim_app
from scripts.commands.render import app as render_app
from scripts.commands.gen_voice import app as gen_voice_app
from scripts.commands.compose import app as compose_app
from scripts.commands.publish import app as publish_app
from scripts.pipeline import app as pipeline_app

app = typer.Typer(
    name="physics",
    help="中国高中物理人教版解题范式视频生产流水线",
    no_args_is_help=True,
)

app.add_typer(scrape_app, name="scrape")
app.add_typer(curate_app, name="curate")
app.add_typer(new_problem_app, name="new-problem")
app.add_typer(gen_script_app, name="gen-script")
app.add_typer(edit_script_app, name="edit-script")
app.add_typer(gen_manim_app, name="gen-manim")
app.add_typer(render_app, name="render")
app.add_typer(gen_voice_app, name="gen-voice")
app.add_typer(compose_app, name="compose")
app.add_typer(publish_app, name="publish")
app.add_typer(pipeline_app, name="pipeline")

if __name__ == "__main__":
    app()
