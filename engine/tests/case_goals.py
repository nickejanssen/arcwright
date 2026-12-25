"""What solving a case means, for the slow searches that check the fast one."""

from engine.case.authored import AuthoredCase, rules


def route_done(case: AuthoredCase, held: frozenset[str]) -> bool:
    return all(
        any(set(route.concepts) <= held for route in truth.routes)
        for truth in case.essential_truths
    )


def slots_done(case: AuthoredCase, held: frozenset[str]) -> bool:
    return all(
        any(rules._answer_needs(slot, a) <= held for a in slot.accepted)
        for slot in case.solution
    )
