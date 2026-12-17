"""Build syntaxes/flac.tmLanguage.json from the word lists in vocab/.

Usage:  python scripts/build_grammar.py

Design (follows the Itasca 9.0 manual, "Command Syntax" and "FISH Rules and Usage"):
  * A command line is NOUN VERB [OPTION...] [MODIFIER...] [RANGE]. The noun and verb(s)
    are matched against vocab/commands.txt; keywords are only coloured inside a command,
    which keeps FISH variable names that happen to match a keyword uncoloured.
  * A command continues onto the next line when the line ends in "..." or "&".
  * ";" starts a comment. Strings use matching single or double quotes, "\\" escapes.
  * FISH: "fish define name" / "fish operator name" ... "end"; statements from the
    "FISH Statements" page; intrinsics are namespaced (math.sqrt, zone.stress.xx, ...).
    Namespaced names may be abbreviated, so any name under a known namespace matches.
  * Inline FISH in commands and FISH fragments go inside [ ].
  * Legacy FLAC 8 commands (prop dens=..., fix x i=1, def ... end) are recognised too.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
VOCAB = ROOT / "vocab"


def words(name):
    lines = (VOCAB / f"{name}.txt").read_text().splitlines()
    return [l.strip() for l in lines if l.strip() and not l.startswith("#")]


def alt(items):
    """Regex alternation, longest first so 'apply-remove' wins over 'apply'."""
    return "|".join(re.escape(w) for w in sorted(set(items), key=lambda w: (-len(w), w)))


B = r"(?<![\w\-.@])"     # word start (words may contain '-')
E = r"(?![\w\-])"        # word end

# --- commands ---------------------------------------------------------------
tree = {}
for c in words("commands"):
    noun, *verbs = c.split()
    tree.setdefault(noun, set()).add(" ".join(verbs))
noun_alts = []
for noun in sorted(tree, key=lambda n: (-len(n), n)):
    paths = alt(tree[noun]).replace(r"\ ", r"\s+")
    noun_alts.append(rf"{re.escape(noun)}\s+(?:{paths})")
# Commands that are written without a verb in practice.
command_begin = rf"(?i)^\s*((?:{'|'.join(noun_alts)})){E}"

# FISH definitions are commands too, but get their own scopes.
FISH_STATEMENTS_BLOCK = ["caseof", "case", "endcase", "command", "endcommand", "end",
                         "exit", "if", "then", "else", "endif", "lock", "loop",
                         "while", "for", "foreach", "endloop", "return", "section",
                         "endsection", "continue"]
FISH_DECLARE = ["global", "local", "struct", "structure"]
# 'end-loop', 'end_if' etc. also appear in Itasca examples.
END_VARIANTS = r"end[\-_](?:if|loop|case|section|command)"

legacy_skip = {"define", "end", "exit", "return"}          # handled as FISH
legacy = [w for w in words("legacy_commands") if w not in legacy_skip]
# FLAC 8 accepted abbreviated commands; these short forms are the common ones.
legacy += ["prop", "ini", "gen", "hist", "res", "int", "struc", "conf", "plo", "pri"]

fish_ns = sorted({f.split(".")[0] for f in words("fish_functions") if "." in f})
fish_bare = [f for f in words("fish_functions") if "." not in f]
legacy_fish = words("legacy_fish")

grammar = {
    "$schema": "https://raw.githubusercontent.com/martinring/tmlanguage/master/tmlanguage.json",
    "name": "FLAC / FISH",
    "scopeName": "source.flac",
    "patterns": [
        {"include": "#comment"},
        {"include": "#fish-define"},
        {"include": "#command"},
        {"include": "#legacy-command"},
        {"include": "#fish"},
    ],
    "repository": {
        "comment": {"name": "comment.line.semicolon.flac", "match": r";.*$"},
        "continuation": {
            "comment": "'...' or '&' at end of line continues a command onto the next line. "
                       "The nested region keeps the enclosing command open across the newline.",
            "begin": r"(\.\.\.|&)(?=\s*(?:;.*)?$)",
            "beginCaptures": {"1": {"name": "punctuation.separator.continuation.flac"}},
            "end": "^",
            "patterns": [{"include": "#comment"}],
        },
        "string": {"patterns": [
            {"name": "string.quoted.double.flac", "begin": "\"", "end": "\"|$",
             "patterns": [{"name": "constant.character.escape.flac", "match": r"\\."}]},
            {"name": "string.quoted.single.flac", "begin": "'", "end": "'|$",
             "patterns": [{"name": "constant.character.escape.flac", "match": r"\\."}]},
        ]},
        "number": {"name": "constant.numeric.flac",
                   "match": r"(?<![\w.])(?:\d+\.?\d*|\.\d+)(?:[eE][\-+]?\d+)?(?![\w])"},
        "constant": {"name": "constant.language.flac",
                     "match": rf"(?i){B}(?:true|false|on|off|null){E}"},
        "inline-fish": {
            "name": "meta.embedded.fish.flac",
            "begin": r"\[", "end": r"\]",
            "beginCaptures": {"0": {"name": "punctuation.section.embedded.begin.flac"}},
            "endCaptures": {"0": {"name": "punctuation.section.embedded.end.flac"}},
            "patterns": [{"include": "#fish-expression"}],
        },
        "fish-define": {"patterns": [
            {"comment": "fish define name(args) / fish operator name(args)",
             "match": r"(?i)^\s*(fish\s+(?:define|operator))\s+([A-Za-z_][\w]*)",
             "captures": {"1": {"name": "keyword.control.define.flac"},
                          "2": {"name": "entity.name.function.flac"}}},
            {"comment": "FLAC 8: def name / define name",
             "match": r"(?i)^\s*(def|define)\s+([A-Za-z_][\w]*)",
             "captures": {"1": {"name": "keyword.control.define.flac"},
                          "2": {"name": "entity.name.function.flac"}}},
        ]},
        "command": {
            "name": "meta.command.flac",
            "begin": command_begin,
            "beginCaptures": {"1": {"name": "keyword.other.command.flac"}},
            "end": "$",
            "applyEndPatternLast": 1,
            "patterns": [{"include": "#command-body"}],
        },
        "legacy-command": {
            "comment": "FLAC 8.1 commands, e.g. 'prop dens=2000', 'fix x i=1'",
            "name": "meta.command.legacy.flac",
            "begin": rf"(?i)^\s*({alt(legacy)}){E}(?!\s*[=(])",
            "beginCaptures": {"1": {"name": "keyword.other.command.legacy.flac"}},
            "end": "$",
            "applyEndPatternLast": 1,
            "patterns": [
                {"include": "#continuation"},
                {"include": "#comment"},
                {"include": "#string"},
                {"include": "#inline-fish"},
                {"name": "variable.parameter.keyword.flac",
                 "match": r"(?i)[A-Za-z_][\w]*(?=\s*=)"},
                {"include": "#constant"},
                {"include": "#number"},
            ],
        },
        "command-body": {"patterns": [
            {"include": "#continuation"},
            {"include": "#comment"},
            {"include": "#string"},
            {"include": "#inline-fish"},
            {"name": "keyword.other.range.flac", "match": rf"(?i){B}range{E}"},
            {"name": "entity.name.type.model.flac",
             "match": rf"(?i){B}(?:{alt(words('cmodels'))}){E}"},
            {"include": "#constant"},
            {"name": "variable.parameter.property.flac",
             "match": rf"(?i){B}(?:{alt(words('properties'))}){E}"},
            {"name": "variable.parameter.keyword.flac",
             "match": rf"(?i){B}(?:{alt(words('keywords'))}){E}"},
            {"include": "#number"},
        ]},
        "fish": {"patterns": [
            {"include": "#comment"},
            {"include": "#inline-fish"},
            {"include": "#fish-expression"},
        ]},
        "fish-expression": {"patterns": [
            {"include": "#comment"},
            {"include": "#string"},
            {"include": "#inline-fish"},
            {"name": "keyword.control.flac",
             "match": rf"(?i){B}(?:{END_VARIANTS}|{alt(FISH_STATEMENTS_BLOCK)}){E}"},
            {"name": "storage.type.flac",
             "match": rf"(?i){B}(?:{alt(FISH_DECLARE)}){E}"},
            {"name": "support.function.fish.flac",
             "match": rf"(?i){B}(?:{alt(fish_ns)})\.[A-Za-z_][\w.\-]*"},
            {"name": "constant.language.flac",
             "match": rf"(?i){B}(?:true|false|null){E}"},
            {"name": "support.function.fish.flac",
             "match": rf"(?i){B}(?:{alt(fish_bare)})(?=\s*\()"},
            {"name": "support.function.fish.legacy.flac",
             "match": rf"(?i){B}(?:{alt(legacy_fish)})(?=\s*\()"},
            {"include": "#number"},
            {"include": "#fish-operator"},
            {"include": "#continuation"},
        ]},
        "fish-operator": {"patterns": [
            {"name": "keyword.operator.member.flac", "match": r"->"},
            {"name": "keyword.operator.split.flac", "match": r"[+\-*/]?=::|::"},
            {"name": "keyword.operator.assignment.flac", "match": r"[+\-*/]=|="},
            {"name": "keyword.operator.comparison.flac", "match": r"==|#|<=|>=|<|>"},
            {"name": "keyword.operator.logical.flac",
             "match": rf"(?i)&|\||~|{B}(?:and|or|not){E}"},
            {"name": "keyword.operator.arithmetic.flac", "match": r"//|[\^/*%+\-]"},
        ]},
    },
}

out = ROOT / "syntaxes" / "flac.tmLanguage.json"
out.write_text(json.dumps(grammar, indent=2) + "\n")
print(f"wrote {out.relative_to(ROOT)}: {len(tree)} nouns, {len(words('commands'))} commands, "
      f"{len(words('keywords'))} keywords, {len(words('cmodels'))} models, "
      f"{len(fish_ns)} FISH namespaces")
