"""Check that every commit of a branch names its ticket and its rule: SHOP-41 R-00.

    python tools/check_rule_numbers.py
    python tools/check_rule_numbers.py --title "SHOP-41 R-00: Every pull request is checked"

The rule is R-00 or has its own heading in docs/fsd.md. GitHub runs the same script on
every pull request. Merge commits are not checked: GitHub writes their text itself when
somebody presses "Update branch".

Exit status: 0 all good, 1 a number is missing or wrong, 2 the check could not run.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

FSD = Path(__file__).resolve().parent.parent / 'docs' / 'fsd.md'
TICKET_AND_RULE = re.compile(r'\bSHOP-\d+ (R-\d\d)\b')
# A rule starts its line, for example "**R-01 (B-3, B-6) The processor fits".
RULE_HEADING = re.compile(r'^\*\*(R-\d\d) \(', re.MULTILINE)


class CannotCheck(Exception):
    pass


def known_rules(fsd):
    rules = set(RULE_HEADING.findall(fsd))
    if not rules:
        raise CannotCheck('No rules found in docs/fsd.md. Has the form of its headings changed?')
    return rules | {'R-00'}


def problem(text, rules):
    """What is wrong with a title or the first line of a commit, or None."""
    named = TICKET_AND_RULE.findall(text)
    if not named:
        return 'has no ticket and rule, for example "SHOP-41 R-00: ..."'
    unknown = [rule for rule in named if rule not in rules]
    if unknown:
        return f'names {", ".join(unknown)}, which is not in docs/fsd.md'
    return None


def commits(base):
    """The short hash and the first line of each commit after base, the oldest first."""
    answer = subprocess.run(
        ['git', 'log', '--no-merges', '--reverse', '--format=%h%x09%s',
         '--end-of-options', f'{base}..HEAD', '--'],
        capture_output=True, text=True)
    if answer.returncode:
        raise CannotCheck(f'git cannot list the commits after "{base}": {answer.stderr.strip()}')
    return [line.split('\t', 1) for line in answer.stdout.splitlines()]


def main(arguments=None):
    parser = argparse.ArgumentParser(
        description='Check that every commit names its ticket and its rule.')
    parser.add_argument('--title', help='also check the title of the pull request')
    parser.add_argument('--base', default='main', help='check the commits after this one (main)')
    options = parser.parse_args(arguments)

    try:
        rules = known_rules(FSD.read_text(encoding='utf-8'))
        texts = [(f'Commit {short}', subject) for short, subject in commits(options.base)]
    except (CannotCheck, OSError) as error:
        print(f'Cannot check: {error}', file=sys.stderr)
        return 2
    if options.title is not None:
        texts.insert(0, ('The title', options.title))

    bad = 0
    for where, text in texts:
        found = problem(text, rules)
        if found:
            bad += 1
            print(f'{where} {found}\n    {text}')
    print(f'Checked: {len(texts)}. Wrong: {bad}.')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
