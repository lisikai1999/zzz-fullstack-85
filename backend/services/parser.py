import re
from dataclasses import dataclass, field


@dataclass
class Species:
    formula: str
    composition: dict = field(default_factory=dict)
    charge: int = 0
    coefficient: int = 1
    side: str = "reactant"


@dataclass
class ParsedEquation:
    reactants: list = field(default_factory=list)
    products: list = field(default_factory=list)
    is_ionic: bool = False
    atoms: list = field(default_factory=list)


def parse_equation(equation_str: str) -> ParsedEquation:
    equation_str = equation_str.strip()

    if "<->" in equation_str or "⇌" in equation_str:
        sep = "<->" if "<->" in equation_str else "⇌"
        parts = equation_str.split(sep)
        is_equilibrium = True
    elif "->" in equation_str:
        parts = equation_str.split("->")
        is_equilibrium = False
    elif "=" in equation_str and "==" not in equation_str:
        parts = equation_str.split("=", 1)
        is_equilibrium = False
    else:
        raise ValueError("No valid separator found. Use '->', '=', or '<->'.")

    if len(parts) != 2:
        raise ValueError("Equation must have exactly two sides.")

    left_str = parts[0].strip()
    right_str = parts[1].strip()

    if not left_str or not right_str:
        raise ValueError("Both sides of the equation must have at least one species.")

    reactants = _parse_side(left_str, "reactant")
    products = _parse_side(right_str, "product")

    is_ionic = any(s.charge != 0 for s in reactants + products)

    all_atoms = set()
    for s in reactants + products:
        all_atoms.update(s.composition.keys())
    atoms = sorted(all_atoms)

    return ParsedEquation(
        reactants=reactants,
        products=products,
        is_ionic=is_ionic,
        atoms=atoms,
    )


def _parse_side(side_str: str, side: str) -> list:
    terms = _split_terms(side_str)
    species_list = []
    for term in terms:
        term = term.strip()
        if not term:
            continue
        sp = _parse_species(term)
        sp.side = side
        species_list.append(sp)
    return species_list


def _split_terms(side_str: str) -> list:
    tokens = []
    current = ""
    i = 0
    while i < len(side_str):
        ch = side_str[i]
        if ch == '+':
            is_charge = _is_charge_sign(side_str, i)
            if is_charge:
                current += ch
            else:
                tokens.append(current)
                current = ""
        elif ch == '-' and i > 0:
            if i + 1 < len(side_str) and side_str[i + 1] == '>':
                current += ch
            else:
                is_charge = _is_charge_sign_minus(side_str, i)
                if is_charge:
                    current += ch
                else:
                    tokens.append(current)
                    current = ""
        else:
            current += ch
        i += 1
    if current.strip():
        tokens.append(current)
    return tokens


def _is_charge_sign(s: str, pos: int) -> bool:
    left = s[:pos].rstrip()
    right = s[pos + 1:]

    if not left:
        return False

    if left[-1].isdigit():
        j = len(left) - 1
        while j >= 0 and left[j].isdigit():
            j -= 1
        if j >= 0 and (left[j].isalpha() or left[j] == ')'):
            if not right.strip() or right.strip()[0] == '+' or right.strip() == "":
                return True
            has_space_before = pos > 0 and s[pos - 1] == ' '
            has_space_after = pos + 1 < len(s) and s[pos + 1] == ' '
            if not has_space_before and has_space_after:
                return True
            if not has_space_before and not has_space_after:
                if right.strip() and right.strip()[0].isupper():
                    return False
                return True
            return False
        return False

    if left[-1].isalpha() or left[-1] == ')':
        has_space_before = pos > 0 and s[pos - 1] == ' '
        has_space_after = pos + 1 < len(s) and s[pos + 1] == ' '
        if not has_space_before:
            return True
        if has_space_before and has_space_after:
            return False
        return False

    return False


def _is_charge_sign_minus(s: str, pos: int) -> bool:
    left = s[:pos].rstrip()
    if not left:
        return False

    if left[-1].isdigit():
        j = len(left) - 1
        while j >= 0 and left[j].isdigit():
            j -= 1
        if j >= 0 and (left[j].isalpha() or left[j] == ')'):
            has_space_before = pos > 0 and s[pos - 1] == ' '
            if not has_space_before:
                return True

    if left[-1].isalpha() or left[-1] == ')':
        has_space_before = pos > 0 and s[pos - 1] == ' '
        if not has_space_before:
            return True

    return False


def _parse_species(term: str) -> Species:
    term = term.strip()

    coeff, rest = _extract_coefficient(term)

    formula, charge = _extract_charge(rest)

    composition = _parse_formula(formula)

    return Species(
        formula=term,
        composition=composition,
        charge=charge,
        coefficient=coeff,
    )


def _extract_coefficient(term: str) -> tuple:
    match = re.match(r'^(\d+)\s*([A-Z(].*)', term)
    if match:
        return int(match.group(1)), match.group(2)
    return 1, term


def _extract_charge(formula: str) -> tuple:
    if not formula:
        return formula, 0

    last_char = formula[-1]
    if last_char not in ('+', '-'):
        return formula, 0

    sign = 1 if last_char == '+' else -1
    rest = formula[:-1]

    if not rest:
        return "", sign

    i = len(rest) - 1
    while i >= 0 and rest[i].isdigit():
        i -= 1

    if i == len(rest) - 1:
        return rest, sign

    num_str = rest[i + 1:]
    before_num = rest[:i + 1]

    if not before_num:
        return "", int(num_str) * sign

    if _is_single_element(before_num):
        return before_num, int(num_str) * sign

    if len(num_str) >= 2:
        for split_pos in range(1, len(num_str)):
            subscript_part = num_str[:split_pos]
            charge_part = num_str[split_pos:]
            candidate_formula = before_num + subscript_part
            if _ends_with_valid_subscript(candidate_formula):
                return candidate_formula, int(charge_part) * sign

    return rest, sign


def _is_single_element(s: str) -> bool:
    if not s:
        return False
    if len(s) == 1 and s[0].isupper():
        return True
    if len(s) == 2 and s[0].isupper() and s[1].islower():
        return True
    return False


def _ends_with_valid_subscript(s: str) -> bool:
    if not s:
        return False
    i = len(s) - 1
    while i >= 0 and s[i].isdigit():
        i -= 1
    if i < 0:
        return False
    return s[i].isalpha() or s[i] == ')'


def _parse_formula(formula: str) -> dict:
    formula = re.sub(r'\(([a-z]+)\)', lambda m: m.group(0), formula)

    state_match = re.match(r'^(.*?)(\([glsaq]+\))$', formula)
    if state_match:
        formula = state_match.group(1)

    tokens = _tokenize_formula(formula)
    composition = _parse_tokens(tokens, 0, len(tokens))[0]
    return composition


def _tokenize_formula(formula: str) -> list:
    tokens = []
    i = 0
    while i < len(formula):
        if formula[i] == '(':
            tokens.append(('LPAREN', '('))
            i += 1
        elif formula[i] == ')':
            tokens.append(('RPAREN', ')'))
            i += 1
        elif formula[i].isupper():
            elem = formula[i]
            i += 1
            while i < len(formula) and formula[i].islower():
                elem += formula[i]
                i += 1
            tokens.append(('ELEMENT', elem))
        elif formula[i].isdigit():
            num = ""
            while i < len(formula) and formula[i].isdigit():
                num += formula[i]
                i += 1
            tokens.append(('NUMBER', int(num)))
        elif formula[i] == '.':
            tokens.append(('DOT', '.'))
            i += 1
        else:
            i += 1
    return tokens


def _parse_tokens(tokens: list, start: int, end: int) -> tuple:
    composition = {}
    i = start

    while i < end:
        tok_type, tok_val = tokens[i]

        if tok_type == 'ELEMENT':
            count = 1
            if i + 1 < end and tokens[i + 1][0] == 'NUMBER':
                count = tokens[i + 1][1]
                i += 2
            else:
                i += 1
            composition[tok_val] = composition.get(tok_val, 0) + count

        elif tok_type == 'LPAREN':
            depth = 1
            j = i + 1
            while j < end and depth > 0:
                if tokens[j][0] == 'LPAREN':
                    depth += 1
                elif tokens[j][0] == 'RPAREN':
                    depth -= 1
                j += 1
            inner_comp, _ = _parse_tokens(tokens, i + 1, j - 1)
            multiplier = 1
            if j < end and tokens[j][0] == 'NUMBER':
                multiplier = tokens[j][1]
                j += 1
            for elem, cnt in inner_comp.items():
                composition[elem] = composition.get(elem, 0) + cnt * multiplier
            i = j

        elif tok_type == 'DOT':
            i += 1
            sub_coeff = 1
            if i < end and tokens[i][0] == 'NUMBER':
                sub_coeff = tokens[i][1]
                i += 1
            sub_comp, new_i = _parse_tokens(tokens, i, end)
            for elem, cnt in sub_comp.items():
                composition[elem] = composition.get(elem, 0) + cnt * sub_coeff
            i = new_i

        else:
            i += 1

    return composition, end
