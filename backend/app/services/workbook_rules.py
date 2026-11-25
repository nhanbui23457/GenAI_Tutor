"""Deterministic workbook rules; accepted values remain on the server."""
import unicodedata


def normalize_value(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def fill_values(selected):
    values = {}
    for item in selected:
        field, separator, value = item.partition(':')
        if not separator or field in values or not value.strip() or len(value) > 200:
            raise ValueError('Incomplete or duplicate workbook field')
        values[field] = normalize_value(value)
    return values


def valid_option_groups(rule):
    options = rule['options']
    if not any('group' in option for option in options):
        return rule['mode'] != 'matching'
    if rule['mode'] not in {'multiple_choice', 'matching'} or not all(
            isinstance(option.get('group'), str) and option['group'].strip() for option in options):
        return False
    groups = {option['group'] for option in options}
    return all(sum(option['id'] in rule['answer'] for option in options
                   if option['group'] == group) == 1 for group in groups)


def valid_rule(rule):
    try:
        options, answer, mode = rule['options'], rule['answer'], rule['mode']
        ids = [option['id'] for option in options]
        if (not ids or len(set(ids)) != len(ids) or not answer
                or any(not isinstance(i, str) or not i for i in ids)
                or any(not isinstance(o['text'], str) or not o['text'].strip() for o in options)):
            return False
        if mode == 'fill':
            values = fill_values(answer)
            accepted = rule.get('accepted', {})
            return (len(ids) <= 30 and not any('group' in o for o in options) and set(values) == set(ids)
                    and set(accepted) <= set(ids)
                    and all(isinstance(v, list) and v and all(isinstance(s, str) and s.strip() for s in v)
                            for v in accepted.values()))
        if mode not in {'single_choice', 'multiple_choice', 'ordering', 'matching'}:
            return False
        if len(set(answer)) != len(answer) or not set(answer) <= set(ids) or not valid_option_groups(rule):
            return False
        if mode == 'single_choice' and len(answer) != 1:
            return False
        alternatives = rule.get('alternative_orders', [])
        if mode == 'ordering':
            return (set(answer) == set(ids) and isinstance(alternatives, list)
                    and all(len(a) == len(ids) and set(a) == set(ids) for a in alternatives))
        return not alternatives
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def grade_fill(rule, selected):
    values = fill_values(selected)
    expected = fill_values(rule['answer'])
    if set(values) != set(expected):
        raise ValueError('Workbook fields must be complete')
    return all(value in {expected[field], *map(normalize_value, rule.get('accepted', {}).get(field, []))}
               for field, value in values.items())
