"""Safe expression evaluation for branching/scoring/blocker rules.

Rules are authored as small boolean expressions in YAML (e.g. "legal_status == 'none'").
We evaluate them with `simpleeval`, never Python's built-in eval, on a whitelisted
namespace. Missing fact names resolve to None instead of raising, so partial profiles
are handled gracefully.
"""

from typing import Any

from simpleeval import DEFAULT_FUNCTIONS, EvalWithCompoundTypes


def coerce_self_stage(facts: dict[str, Any]) -> dict[str, Any]:
    """Self-declared stage arrives as a choice string ("4"); rules expect an int."""
    out = dict(facts)
    if "self_stage" in out and out["self_stage"] is not None:
        try:
            out["self_stage"] = int(out["self_stage"])
        except (TypeError, ValueError):
            out["self_stage"] = None
    return out


def build_names(facts: dict[str, Any], all_fact_keys: list[str], extra: dict[str, Any]) -> dict:
    """Namespace = every known fact key (default None) + actual facts + extras (dim scores)."""
    names: dict[str, Any] = {k: None for k in all_fact_keys}
    names.update(coerce_self_stage(facts))
    names.update(extra)
    return names


def evaluate(expr: str, names: dict[str, Any]) -> bool:
    """Evaluate a boolean rule expression. Any error -> False (fail safe / fail closed)."""
    if not expr:
        return True
    # Keep simpleeval's safe default functions (len, int, str, ...) and add our `get` helper.
    functions = {
        **DEFAULT_FUNCTIONS,
        "len": len,
        "get": lambda k, d=None: names.get(k, d) if names.get(k) is not None else d,
    }
    evaluator = EvalWithCompoundTypes(names=names, functions=functions)
    try:
        return bool(evaluator.eval(expr))
    except Exception:
        return False
