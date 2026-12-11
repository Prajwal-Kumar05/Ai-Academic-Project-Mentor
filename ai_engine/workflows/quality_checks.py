def validate_blueprint_consistency(blueprint: dict, duration_weeks: int) -> dict:
    errors, warnings, checks_passed = [], [], []
    for section in ("feasibility", "scope", "technology", "planning", "risk"):
        value = blueprint.get(section)
        if not value:
            errors.append(f"Missing section: {section}")
        elif not isinstance(value, dict):
            errors.append(f"Invalid section format for: {section}")
        else:
            checks_passed.append(f"{section}_present")

    planning = blueprint.get("planning") or {}
    if planning and isinstance(planning, dict):
        if planning.get("total_duration_weeks") != duration_weeks:
            errors.append("Planning duration does not match requested duration.")
        else:
            checks_passed.append("duration_matches")

        phases = planning.get("phases") or []
        if not phases:
            errors.append("Planning has no phases.")
        else:
            checks_passed.append("phases_present")

        for phase in phases:
            name = phase.get("phase_name", "Unnamed phase")
            start, length = phase.get("start_week", 0), phase.get("duration_weeks", 0)
            if start < 1 or length < 1 or start + length - 1 > duration_weeks:
                errors.append(f"Phase {name!r} has invalid or out-of-range week bounds.")
            if not phase.get("tasks"):
                warnings.append(f"Phase {name!r} has no tasks.")
            if not phase.get("deliverables"):
                warnings.append(f"Phase {name!r} has no deliverables.")

        milestones = planning.get("weekly_milestones")
        if isinstance(milestones, list) and milestones:
            weeks = [m.get("week_number") for m in milestones if isinstance(m, dict)]
            expected = list(range(1, duration_weeks + 1))
            if sorted(weeks) != expected:
                warnings.append("Weekly milestones do not cleanly cover weeks 1..duration_weeks.")
            else:
                checks_passed.append("weekly_milestones_complete")

    risks = (blueprint.get("risk") or {}).get("risks", [])
    if not risks:
        warnings.append("Risk section has no identified risks.")
    else:
        checks_passed.append("risks_identified")
    for risk in risks:
        if not risk.get("mitigation"):
            warnings.append(f"Risk {risk.get('risk', 'unknown')!r} has no mitigation.")

    score = max(0, 100 - (len(errors) * 25) - (len(warnings) * 5))
    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "warning_count": len(warnings),
        "checks_passed": checks_passed,
        "quality_score": score,
    }
