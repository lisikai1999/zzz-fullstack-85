import sqlite3
import re
from database.init_db import get_connection


def calculate_thermodynamics(equation: str, method: str, temperature: float,
                             bonds_broken: dict = None, bonds_formed: dict = None) -> dict:
    species_with_coeffs = _parse_thermo_equation(equation)
    if not species_with_coeffs:
        return {"success": False, "error": "无法解析方程式中的物种和系数"}

    reactants = species_with_coeffs["reactants"]
    products = species_with_coeffs["products"]

    steps = []

    if method == "formation_enthalpy":
        result = _calc_by_formation_enthalpy(reactants, products, temperature, steps)
    elif method == "bond_energy":
        result = _calc_by_bond_energy(reactants, products, temperature, steps,
                                      bonds_broken, bonds_formed)
    else:
        return {"success": False, "error": f"未知方法: {method}"}

    return result


def _parse_thermo_equation(equation: str) -> dict:
    if "<->" in equation:
        sides = equation.split("<->")
    elif "->" in equation:
        sides = equation.split("->")
    elif "=" in equation:
        sides = equation.split("=", 1)
    else:
        return None

    if len(sides) != 2:
        return None

    reactants = _parse_thermo_side(sides[0].strip())
    products = _parse_thermo_side(sides[1].strip())

    return {"reactants": reactants, "products": products}


def _parse_thermo_side(side_str: str) -> list:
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
        result.append((coeff, formula))
    return result


def _calc_by_formation_enthalpy(reactants, products, temperature, steps) -> dict:
    conn = get_connection()
    cursor = conn.cursor()

    step1_lines = []
    missing = []

    reactant_data = []
    for coeff, formula in reactants:
        cursor.execute("SELECT delta_hf FROM formation_enthalpies WHERE formula = ?", (formula,))
        row = cursor.fetchone()
        if row is None:
            missing.append(formula)
            continue
        reactant_data.append((coeff, formula, row[0]))
        step1_lines.append(f"ΔHf°({formula}) = {row[0]} kJ/mol")

    product_data = []
    for coeff, formula in products:
        cursor.execute("SELECT delta_hf FROM formation_enthalpies WHERE formula = ?", (formula,))
        row = cursor.fetchone()
        if row is None:
            missing.append(formula)
            continue
        product_data.append((coeff, formula, row[0]))
        step1_lines.append(f"ΔHf°({formula}) = {row[0]} kJ/mol")

    if missing:
        conn.close()
        return {
            "success": False,
            "error": f"数据库中缺少以下物种的生成焓数据: {', '.join(missing)}",
            "steps": steps,
        }

    steps.append({
        "step": 1,
        "title": "查询标准生成焓数据",
        "content": "\n".join(step1_lines),
    })

    sum_products = sum(coeff * dhf for coeff, _, dhf in product_data)
    sum_reactants = sum(coeff * dhf for coeff, _, dhf in reactant_data)
    delta_h = sum_products - sum_reactants

    prod_expr = " + ".join(f"{c}×({dhf})" for c, f, dhf in product_data)
    react_expr = " + ".join(f"{c}×({dhf})" for c, f, dhf in reactant_data)
    steps.append({
        "step": 2,
        "title": "应用盖斯定律: ΔH = Σ ΔHf°(生成物) - Σ ΔHf°(反应物)",
        "content": f"ΔH = [{prod_expr}] - [{react_expr}]\n"
                   f"ΔH = {sum_products:.1f} - ({sum_reactants:.1f})\n"
                   f"ΔH = {delta_h:.1f} kJ/mol",
    })

    delta_s = _calc_entropy(reactants, products, cursor, steps)

    conn.close()

    delta_g = None
    if delta_s is not None:
        delta_g = delta_h - temperature * (delta_s / 1000.0)
        spontaneous = delta_g < 0

        steps.append({
            "step": 4,
            "title": "计算吉布斯自由能: ΔG = ΔH - TΔS",
            "content": f"ΔG = {delta_h:.1f} - {temperature} × ({delta_s:.1f}/1000)\n"
                       f"ΔG = {delta_h:.1f} - {temperature * delta_s / 1000.0:.1f}\n"
                       f"ΔG = {delta_g:.1f} kJ/mol\n"
                       f"{'ΔG < 0: 反应在 ' + str(temperature) + ' K 下可自发进行' if spontaneous else 'ΔG > 0: 反应在 ' + str(temperature) + ' K 下不能自发进行，需要外界提供能量'}",
        })
    else:
        spontaneous = None

    return {
        "success": True,
        "delta_h": round(delta_h, 1),
        "delta_s": round(delta_s, 1) if delta_s is not None else None,
        "delta_g": round(delta_g, 1) if delta_g is not None else None,
        "spontaneous": spontaneous,
        "steps": steps,
    }


def _calc_entropy(reactants, products, cursor, steps) -> float:
    step_lines = []
    missing = []

    react_entropy = []
    for coeff, formula in reactants:
        cursor.execute("SELECT entropy FROM standard_entropies WHERE formula = ?", (formula,))
        row = cursor.fetchone()
        if row is None:
            missing.append(formula)
            continue
        react_entropy.append((coeff, formula, row[0]))

    prod_entropy = []
    for coeff, formula in products:
        cursor.execute("SELECT entropy FROM standard_entropies WHERE formula = ?", (formula,))
        row = cursor.fetchone()
        if row is None:
            missing.append(formula)
            continue
        prod_entropy.append((coeff, formula, row[0]))

    if missing:
        steps.append({
            "step": 3,
            "title": "计算熵变",
            "content": f"缺少以下物种的标准熵数据: {', '.join(missing)}\n无法计算ΔS",
        })
        return None

    sum_prod_s = sum(c * s for c, _, s in prod_entropy)
    sum_react_s = sum(c * s for c, _, s in react_entropy)
    delta_s = sum_prod_s - sum_react_s

    prod_expr = " + ".join(f"{c}×{s}" for c, f, s in prod_entropy)
    react_expr = " + ".join(f"{c}×{s}" for c, f, s in react_entropy)
    step_lines.append(f"ΔS = [{prod_expr}] - [{react_expr}]")
    step_lines.append(f"ΔS = {sum_prod_s:.1f} - {sum_react_s:.1f}")
    step_lines.append(f"ΔS = {delta_s:.1f} J/(mol·K)")

    steps.append({
        "step": 3,
        "title": "计算标准熵变: ΔS = Σ S°(生成物) - Σ S°(反应物)",
        "content": "\n".join(step_lines),
    })

    return delta_s


def _calc_by_bond_energy(reactants, products, temperature, steps,
                         bonds_broken=None, bonds_formed=None) -> dict:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT bond_type, energy FROM bond_energies")
    bond_data = {row[0]: row[1] for row in cursor.fetchall()}
    conn.close()

    if not bonds_broken or not bonds_formed:
        return {
            "success": False,
            "error": "键能法需要提供断裂键和形成键的数据。请在 bonds_broken 和 bonds_formed 中指定各类键的数量。",
            "steps": [{
                "step": 1,
                "title": "键能法使用说明",
                "content": "ΔH ≈ Σ(断裂的化学键键能) - Σ(形成的化学键键能)\n\n"
                           "使用方法：\n"
                           "  bonds_broken: 反应物中需要断裂的键及数量，如 {\"C-H\": 4, \"O=O\": 2}\n"
                           "  bonds_formed: 生成物中新形成的键及数量，如 {\"C=O\": 2, \"O-H\": 4}\n\n"
                           "可用键类型:\n" +
                           "\n".join(f"  {k}: {v} kJ/mol" for k, v in sorted(bond_data.items())),
            }],
            "available_bonds": bond_data,
        }

    missing_broken = [b for b in bonds_broken if b not in bond_data]
    missing_formed = [b for b in bonds_formed if b not in bond_data]
    if missing_broken or missing_formed:
        missing_all = missing_broken + missing_formed
        return {
            "success": False,
            "error": f"数据库中找不到以下键的键能数据: {', '.join(missing_all)}",
            "steps": [],
            "available_bonds": bond_data,
        }

    broken_details = []
    total_broken = 0.0
    for bond, count in bonds_broken.items():
        energy = bond_data[bond]
        subtotal = count * energy
        total_broken += subtotal
        broken_details.append(f"  {count} × {bond} = {count} × {energy} = {subtotal:.1f} kJ/mol")

    steps.append({
        "step": 1,
        "title": "计算断裂化学键吸收的能量（断键吸热）",
        "content": "反应物中断裂的化学键:\n" + "\n".join(broken_details) +
                   f"\n\n断键总能量 = {total_broken:.1f} kJ/mol",
    })

    formed_details = []
    total_formed = 0.0
    for bond, count in bonds_formed.items():
        energy = bond_data[bond]
        subtotal = count * energy
        total_formed += subtotal
        formed_details.append(f"  {count} × {bond} = {count} × {energy} = {subtotal:.1f} kJ/mol")

    steps.append({
        "step": 2,
        "title": "计算形成化学键释放的能量（成键放热）",
        "content": "生成物中形成的化学键:\n" + "\n".join(formed_details) +
                   f"\n\n成键总能量 = {total_formed:.1f} kJ/mol",
    })

    delta_h = total_broken - total_formed

    steps.append({
        "step": 3,
        "title": "计算反应焓变: ΔH = 断键能量 - 成键能量",
        "content": f"ΔH = {total_broken:.1f} - {total_formed:.1f}\n"
                   f"ΔH = {delta_h:.1f} kJ/mol\n\n"
                   f"{'ΔH < 0: 成键释放的能量 > 断键吸收的能量，反应放热' if delta_h < 0 else 'ΔH > 0: 断键吸收的能量 > 成键释放的能量，反应吸热'}",
    })

    delta_g = None
    spontaneous = None
    if delta_h < 0:
        steps.append({
            "step": 4,
            "title": "自发性初步判断",
            "content": f"ΔH = {delta_h:.1f} kJ/mol < 0（放热反应）\n"
                       "键能法无法精确计算ΔS，但放热反应在常温下通常倾向于自发进行。\n"
                       "若需精确判断，请使用标准生成焓法计算ΔG。",
        })
    else:
        steps.append({
            "step": 4,
            "title": "自发性初步判断",
            "content": f"ΔH = {delta_h:.1f} kJ/mol > 0（吸热反应）\n"
                       "吸热反应需要在高温下才可能自发（当TΔS > ΔH 时）。\n"
                       "若需精确判断，请使用标准生成焓法计算ΔG。",
        })

    return {
        "success": True,
        "delta_h": round(delta_h, 1),
        "delta_s": None,
        "delta_g": delta_g,
        "spontaneous": spontaneous,
        "steps": steps,
        "available_bonds": bond_data,
    }
