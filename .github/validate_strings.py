import html
import os
import re
import sys
import xml.etree.ElementTree as ElementTree
from bisect import bisect_left
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_STRINGS = ROOT / 'values' / 'strings.xml'

COMMENT_RE = re.compile(r'<!--.*?-->', re.DOTALL)
NAME_RE = re.compile(r'\bname="(?P<name>[^"]+)"')
QUANTITY_RE = re.compile(r'\bquantity="(?P<quantity>[^"]+)"')
MARKUP_RE = re.compile(r'<[^>]*>')
# No space flag, so a literal percent sign like "100 % de" is not read as "% d".
PLACEHOLDER_RE = re.compile(r'%(?P<index>\d+\$)?[-#+0,(]*\d*(?:\.\d+)?(?P<conversion>[a-zA-Z])')
QUANTITIES = ('zero', 'one', 'two', 'few', 'many', 'other')


def element_re(tag):
    # The text can't contain another opening tag, so a broken closing tag never swallows the next element.
    return re.compile(
        rf'<{tag}(?=[\s/>])(?P<attributes>[^>]*?)(?:/>|>(?P<text>(?:(?!<{tag}[\s/>]).)*?)</{tag}>)',
        re.DOTALL,
    )


STRING_RE = element_re('string')
PLURALS_RE = element_re('plurals')
ITEM_RE = element_re('item')
ELEMENT_TAG_RE = re.compile(r'<(?:string|plurals|item)[\s/>]|</(?:string|plurals|item)>')


def blank(text):
    # Keeps the length and the newlines, so offsets and line numbers stay the same.
    return re.sub(r'[^\n]', ' ', text)


def blank_out(match):
    return blank(match.group())


def blank_plurals_tags(match):
    # Keeps the body, where a broken item may be left.
    if match.group('text') is None:
        return blank_out(match)
    start, end = match.start('text') - match.start(), match.end('text') - match.start()
    return blank(match.group()[:start]) + match.group('text') + blank(match.group()[end:])


def line_finder(content):
    """Returns a function that gives the line of an offset in content."""
    newlines = [match.start() for match in re.finditer('\n', content)]
    return lambda offset: bisect_left(newlines, offset) + 1


def placeholders(text):
    """Returns the placeholders of a string, numbering bare ones so %s matches %1$s."""
    result = []
    # Like Java, bare placeholders are numbered among themselves, and %n takes no argument. Markup is left out, so
    # an attribute like example="98%" is not read as a placeholder.
    bare_count = 0
    for match in PLACEHOLDER_RE.finditer(MARKUP_RE.sub('', text).replace('%%', '')):
        conversion = match.group('conversion')
        if conversion == 'n':
            result.append('%n')
            continue
        index = match.group('index')
        if not index:
            bare_count += 1
            index = f'{bare_count}$'
        result.append(f'%{index}{conversion}')
    return sorted(result)


def read_resources(path, errors):
    """Returns the strings as (line, name, text) and the plurals as (line, name, [(line, quantity, text)])."""
    try:
        content = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        errors.append((path, 1, 'The file must be saved as UTF-8'))
        return [], []
    xml_error = None
    try:
        ElementTree.fromstring(content)
    except ElementTree.ParseError as parse_error:
        xml_error = (parse_error.position[0], f'Invalid XML: {parse_error}')

    uncommented = COMMENT_RE.sub(blank_out, content)
    line_at = line_finder(uncommented)

    strings = []
    for match in STRING_RE.finditer(uncommented):
        name = NAME_RE.search(match.group('attributes'))
        if name:
            strings.append((line_at(match.start()), name.group('name'), match.group('text') or ''))
        else:
            errors.append((path, line_at(match.start()), 'String without a name'))

    plurals = []
    for match in PLURALS_RE.finditer(uncommented):
        name = NAME_RE.search(match.group('attributes'))
        if not name:
            errors.append((path, line_at(match.start()), 'Plurals without a name'))
            continue
        items = []
        if match.group('text'):
            for item in ITEM_RE.finditer(uncommented, match.start('text'), match.end('text')):
                quantity = QUANTITY_RE.search(item.group('attributes'))
                items.append((line_at(item.start()), quantity.group('quantity') if quantity else None, item.group('text') or ''))
        plurals.append((line_at(match.start()), name.group('name'), items))

    # Whatever tag is left after removing the valid elements belongs to a broken one.
    leftover = PLURALS_RE.sub(blank_plurals_tags, STRING_RE.sub(blank_out, ITEM_RE.sub(blank_out, uncommented)))
    broken_lines = sorted({line_at(tag.start()) for tag in ELEMENT_TAG_RE.finditer(leftover)})
    for line in broken_lines:
        errors.append((path, line, 'Broken tag, each string must be written as <string name="...">...</string>, '
                                   'and each plural as <item quantity="...">...</item> inside <plurals name="...">'))
    # A broken tag makes the parser fail further down, so only an error before it is a separate problem.
    if xml_error and (not broken_lines or xml_error[0] < broken_lines[0]):
        errors.append((path, *xml_error))
    return strings, plurals


def known_entries(path, entries, base, kind, errors):
    """Yields the entries that English has, and reports the duplicate and unknown ones."""
    seen = set()
    for entry in entries:
        line, name, _ = entry
        if name in seen:
            errors.append((path, line, f'Duplicate {kind} "{name}"'))
            continue
        seen.add(name)
        if name not in base:
            errors.append((path, line, f'Unknown {kind} "{name}", it is not in values/strings.xml'))
            continue
        yield entry


def validate_strings(path, strings, base, errors):
    for line, name, text in known_entries(path, strings, base, 'string', errors):
        if placeholders(text) != base[name]:
            expected = ', '.join(base[name]) or 'none'
            errors.append((path, line, f'"{name}" must keep the same placeholders as English: {expected}'))


def validate_plurals(path, plurals, base, errors):
    for line, name, items in known_entries(path, plurals, base, 'plurals', errors):
        # Each language has its own quantities, so an item can only use placeholders that English uses somewhere.
        allowed = base[name]
        quantities = set()
        for item_line, quantity, text in items:
            if quantity not in QUANTITIES:
                expected = ', '.join(QUANTITIES)
                errors.append((path, item_line, f'"{name}" has an item with an invalid quantity, it must be one of {expected}'))
            elif quantity in quantities:
                errors.append((path, item_line, f'"{name}" has the quantity "{quantity}" twice'))
            quantities.add(quantity)

            if not set(placeholders(text)) <= allowed:
                expected = ', '.join(sorted(allowed)) or 'none'
                errors.append((path, item_line, f'"{name}" can only use the placeholders English uses: {expected}'))
        if 'other' not in quantities:
            errors.append((path, line, f'"{name}" must have an "other" item'))


def report(errors):
    errors.sort(key=lambda error: (error[0], error[1]))
    for path, line, text in errors:
        # GitHub shows these as annotations on the pull request diff, up to 10 of them.
        message = text.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
        print(f'::error file={path.relative_to(ROOT)},line={line}::{message}')
    errors_text = f'{len(errors)} {"error" if len(errors) == 1 else "errors"} found'
    print(errors_text)

    # The run's summary page lists every error, including the ones past the annotation limit.
    summary_path = os.getenv('GITHUB_STEP_SUMMARY')
    if summary_path and errors:
        with open(summary_path, 'a', encoding='utf-8') as summary:
            summary.write(f'### {errors_text}\n\n| File | Line | Error |\n| --- | --- | --- |\n')
            for path, line, text in errors:
                cell = html.escape(text, quote=False).replace('|', '\\|').replace('\n', ' ')
                summary.write(f'| {path.relative_to(ROOT)} | {line} | {cell} |\n')


def main():
    errors = []
    base_strings, base_plurals = read_resources(BASE_STRINGS, errors)
    strings = {name: placeholders(text) for _, name, text in base_strings}
    plurals = {name: {placeholder for _, _, text in items for placeholder in placeholders(text)} for _, name, items in base_plurals}
    # English is checked against itself first, translations are only compared to a valid base.
    validate_strings(BASE_STRINGS, base_strings, strings, errors)
    validate_plurals(BASE_STRINGS, base_plurals, plurals, errors)
    if not errors:
        for path in sorted(ROOT.glob('values-*/strings.xml')):
            translated_strings, translated_plurals = read_resources(path, errors)
            validate_strings(path, translated_strings, strings, errors)
            validate_plurals(path, translated_plurals, plurals, errors)
    report(errors)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
