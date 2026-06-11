import numpy as np
import re


def calculate_equilibrium(equation: str, initial_conc: dict, kc: float, temperature: float) -> dict:
    parsed = _parse_eq_equation(equation)
    if not parsed:
        return {"success": False, "error": "无法解析平衡方程式，请使用 '<->' 表示可逆反应"}

    reactants = parsed["reactants"]
    products = parsed["products"]

    all_species = [(c, f, "reactant") for c, f in reactants] + [(c, f, "product") for c, f in products]

    steps = []

    ice_initial = []
    ice_change = []
    ice_equil = []
    headers = []

    for coeff, formula, side in all_species:
        headers.append(formula)
        c0 = initial_conc.get(formula, 0.0)
        ice_initial.append(c0)

        if side == "reactant":
            ice_change.append(f"-{coeff}x" if coeff > 1 else "-x")
            ice_equil.append(f"{c0}-{coeff}x" if coeff > 1 else f"{c0}-x")
        else:
            ice_change.append(f"+{coeff}x" if coeff > 1 else "+x")
            ice_equil.append(f"{c0}+{coeff}x" if coeff > 1 else f"{c0}+x")

    ice_table = {
        "headers": ["物种"] + headers,
        "initial": ice_initial,
        "change": ice_change,
        "equilibrium": ice_equil,
    }

    steps.append({
        "step": 1,
        "title": "建立ICE表 (初始-变化-平衡)",
        "content": _format_ice_table(headers, ice_initial, ice_change, ice_equil),
    })

    react_coeffs = [(coeff, formula) for coeff, formula, side in all_species if side == "reactant"]
    prod_coeffs = [(coeff, formula) for coeff, formula, side in all_species if side == "product"]

    kc_expr_num = " × ".join(
        f"({initial_conc.get(f, 0.0)}+{c}x)^{c}" if c > 1 else f"({initial_conc.get(f, 0.0)}+x)"
        for c, f in prod_coeffs
    )
    kc_expr_den = " × ".join(
        f"({initial_conc.get(f, 0.0)}-{c}x)^{c}" if c > 1 else f"({initial_conc.get(f, 0.0)}-x)"
        for c, f in react_coeffs
    )

    steps.append({
        "step": 2,
        "title": "写出平衡常数表达式",
        "content": f"Kc = {kc_expr_num} / ({kc_expr_den})\n"
                   f"Kc = {kc}",
    })

    x_val = _solve_equilibrium_polynomial(reactants, products, initial_conc, kc, steps)

    if x_val is None:
        return {
            "success": False,
            "error": "无法求解平衡方程，没有物理意义的根（所有浓度必须非负）",
            "steps": steps,
            "ice_table": ice_table,
        }

    eq_conc = {}
    for coeff, formula, side in all_species:
        c0 = initial_conc.get(formula, 0.0)
        if side == "reactant":
            eq_conc[formula] = float(round(c0 - coeff * x_val, 4))
        else:
            eq_conc[formula] = float(round(c0 + coeff * x_val, 4))

    conversion_rate = {}
    for coeff, formula in reactants:
        c0 = initial_conc.get(formula, 0.0)
        if c0 > 0:
            conversion_rate[formula] = float(round(coeff * x_val / c0, 4))

    steps.append({
        "step": 5,
        "title": "计算转化率",
        "content": "\n".join(
            f"转化率({f}) = {coeff}×{x_val:.4f} / {initial_conc.get(f, 0.0)} = {conversion_rate.get(f, 0)*100:.1f}%"
            for coeff, f in reactants if initial_conc.get(f, 0.0) > 0
        ),
    })

    return {
        "success": True,
        "equilibrium_concentrations": eq_conc,
        "conversion_rate": conversion_rate,
        "ice_table": ice_table,
        "steps": steps,
    }


def _parse_eq_equation(equation: str) -> dict:
    if "<->" in equation:
        sides = equation.split("<->")
    elif "⇌" in equation:
        sides = equation.split("⇌")
    else:
        return None

    if len(sides) != 2:
        return None

    reactants = _parse_side(sides[0].strip())
    products = _parse_side(sides[1].strip())
    return {"reactants": reactants, "products": products}


def _parse_side(side_str: str) -> list:
    terms = re.split(r'\s*\+\s*', side_str)
    result = []
    for term in terms:
        term = term.strip()
        if not term:
            continue
        match = re.match(r'^(\d+)\s*(.+)$', term)
        if match:
            coeff = int(match.group(1))
            formula = match.group(2).strip()
        else:
            coeff = 1
            formula = term

        formula = re.sub(r'\([glsaq]+\)$', '', formula)
        result.append((coeff, formula))
    return result


def _solve_equilibrium_polynomial(reactants, products, initial_conc, kc, steps) -> float:
    from numpy.polynomial import polynomial as P

    num_poly = np.array([1.0])
    for coeff, formula in products:
        c0 = initial_conc.get(formula, 0.0)
        term = np.array([c0, coeff * 1.0])
        for _ in range(coeff):
            num_poly = np.convolve(num_poly, term)

    den_poly = np.array([1.0])
    for coeff, formula in reactants:
        c0 = initial_conc.get(formula, 0.0)
        term = np.array([c0, -coeff * 1.0])
        for _ in range(coeff):
            den_poly = np.convolve(den_poly, term)

    equation_poly = np.zeros(max(len(num_poly), len(den_poly)))
    for i in range(len(num_poly)):
        equation_poly[i] += num_poly[i]
    kc_den = kc * den_poly
    for i in range(len(kc_den)):
        if i < len(equation_poly):
            equation_poly[i] -= kc_den[i]
        else:
            equation_poly = np.append(equation_poly, [-kc_den[i]])

    equation_poly_final = equation_poly[::-1]

    steps.append({
        "step": 3,
        "title": "展开多项式方程并求解",
        "content": f"多项式系数 (高次到低次): [{', '.join(f'{c:.4f}' for c in equation_poly_final)}]\n"
                   f"方程次数: {len(equation_poly_final) - 1}",
    })

    if len(equation_poly_final) < 2:
        return None

    roots = np.roots(equation_poly_final)

    real_roots = []
    for r in roots:
        if abs(r.imag) < 1e-10:
            real_roots.append(r.real)

    valid_roots = []
    all_species = [(c, f, "reactant") for c, f in reactants] + [(c, f, "product") for c, f in products]
    for x in real_roots:
        valid = True
        for coeff, formula, side in all_species:
            c0 = initial_conc.get(formula, 0.0)
            if side == "reactant":
                if c0 - coeff * x < -1e-10:
                    valid = False
                    break
            else:
                if c0 + coeff * x < -1e-10:
                    valid = False
                    break
        if valid and x >= -1e-10:
            valid_roots.append(max(0, x))

    steps.append({
        "step": 4,
        "title": "筛选物理意义的根",
        "content": f"所有实数根: [{', '.join(f'{r:.4f}' for r in real_roots)}]\n"
                   f"满足浓度非负条件的根: [{', '.join(f'{r:.4f}' for r in valid_roots)}]\n"
                   f"{'选取 x = ' + f'{valid_roots[0]:.4f}' if valid_roots else '无有效根'}",
    })

    if not valid_roots:
        return None

    return valid_roots[0]


def _format_ice_table(headers, initial, change, equilibrium):
    lines = []
    col_width = 12
    header_line = "物种".ljust(col_width) + "".join(h.center(col_width) for h in headers)
    lines.append(header_line)
    lines.append("-" * len(header_line))
    init_line = "初始(I)".ljust(col_width) + "".join(f"{v:.4f}".center(col_width) for v in initial)
    lines.append(init_line)
    change_line = "变化(C)".ljust(col_width) + "".join(c.center(col_width) for c in change)
    lines.append(change_line)
    equil_line = "平衡(E)".ljust(col_width) + "".join(e.center(col_width) for e in equilibrium)
    lines.append(equil_line)
    return "\n".join(lines)
