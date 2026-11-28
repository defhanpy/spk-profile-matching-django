from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    if isinstance(dictionary, dict):
        return dictionary.get(key)
    return None


@register.filter
def get_candidate_sub_id(candidate, criteria_id):
    if not candidate:
        return None
    for score in candidate.scores.all():
        if score.criteria_id == criteria_id:
            return score.sub_criteria_id
    return None


@register.filter
def candidate_score_count(candidate):
    if not candidate:
        return 0
    if hasattr(candidate, 'scores_count'):
        return candidate.scores_count
    return candidate.scores.count()


@register.filter
def is_candidate_complete(candidate, total_criteria):
    if not candidate:
        return False
    count = candidate.scores.count() if not hasattr(candidate, 'scores_count') else candidate.scores_count
    return count == total_criteria


@register.filter
def format_decimal_2(val):
    if val is None or val == '':
        return '—'
    try:
        return f"{float(val):.2f}"
    except (ValueError, TypeError):
        return str(val)


@register.filter
def format_decimal_1(val):
    if val is None or val == '':
        return '—'
    try:
        return f"{float(val):.1f}"
    except (ValueError, TypeError):
        return str(val)


@register.filter
def initial(val):
    if val:
        return str(val)[0].upper()
    return '?'


@register.filter
def progress_percent(total):
    try:
        return (float(total) / 5.0) * 100.0
    except (ValueError, TypeError):
        return 0.0
