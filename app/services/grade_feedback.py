"""Expose already-recorded rubric judgments after submission, without regrading."""


def answer_state(answer, correct, points, *, pending=False, scored=True):
    if pending:
        return 'pending'
    if not scored:
        return 'excluded'
    if not any(v is not None and str(v).strip() != '' for v in (answer or {}).values()):
        return 'unanswered'
    if correct:
        return 'correct'
    return 'partial' if (points or 0) > 0 else 'incorrect'


def breakdown(snapshot, diagnostic):
    spec = snapshot.get('answer_spec') or {}
    if diagnostic.get('grading_pending'):
        return []
    rows = []
    criteria = spec.get('rubric_criteria') or []
    credits = diagnostic.get('criterion_credit')
    if isinstance(credits, list) and len(credits) == len(criteria) and criteria:
        weight = float(spec.get('points', 1)) / len(criteria)
        for index, (criterion, credit) in enumerate(zip(criteria, credits)):
            reasons = diagnostic.get('criterion_rationales') or []
            rows.append(dict(label=f'Criterion {index + 1}', criterion=criterion,
                points=round(float(credit)*weight,3), max_points=weight,
                rationale=reasons[index] if index < len(reasons) else ''))
    parts = spec.get('labeled_parts') or {}
    aliases = (spec.get('specimen_grid') or {}).get('aliases') or {}
    for label, credit in (diagnostic.get('label_credit') or {}).items():
        maxima = diagnostic.get('label_max_points') or {}
        weight = maxima.get(label, diagnostic.get('points_per_label'))
        if weight is None:
            continue
        criterion = parts.get(label, {}).get('rubric') or f"Identify specimen {label}: {', '.join(aliases.get(label, []))}"
        rows.append(dict(label=f'Part {label}', criterion=criterion,
            points=round(float(credit)*float(weight),3),max_points=weight,
            rationale=(diagnostic.get('label_rationales') or {}).get(label,'')))
    return rows
