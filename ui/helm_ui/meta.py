"""GET /api/meta: the config in force (the top bar) and the screens the front end loads."""

from .core import STATIC, json_response, route


def views():
    """Every static/views/<name>.js, by name. The front end imports each and builds the nav from
    what each exports, so a new screen is one new file."""
    return sorted(p.stem for p in (STATIC / "views").glob("*.js"))


@route("GET", "/api/meta")
def meta(ctx, req):
    return json_response({"config": ctx.summary(), "views": views()})
