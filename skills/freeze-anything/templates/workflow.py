# <what this does, one line>
#
#   python workflow.py run -i <input>=<value>
#   python workflow.py run -i <input>=<value> --live

from freeze import Workflow, expect

wf = Workflow(
    "<name>",
    version="1",
    description="<one line>",
    inputs={
        "<required>": None,
        "<optional>": "<default>",
        "<token_env>": "<ENV_VAR_NAME>",
    },
)

FIELDS = {"<a>", "<b>"}  # what the original run saw


@wf.step("fetch")
def fetch(ctx):
    """<one line>"""
    data = ...
    expect(data, "nothing came back")
    return data


@wf.step("transform")
def transform(ctx):
    """<one line>"""
    rows = ctx["fetch"]
    expect(FIELDS <= set(rows[0]), "fields changed")
    return rows


@wf.step("classify", judgment=True)
def classify(ctx):
    """<why this needs a model>"""
    out = ctx.judge(
        'Reply with json {"label": ...} for: ...',
        required_keys=("label",),
        fallback=lambda: {"label": "review"},
    )
    expect(out["label"] in {"a", "b", "review"}, f"bad label {out['label']}")
    return out


@wf.step("publish", side_effect=True)
def publish(ctx):
    """<what changes outside>"""
    ...
    return "done"


if __name__ == "__main__":
    raise SystemExit(wf.main())
