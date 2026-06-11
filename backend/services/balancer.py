import numpy as np
from math import gcd
from functools import reduce

from services.parser import ParsedEquation, Species


def balance_equation(parsed: ParsedEquation) -> dict:
    all_species = parsed.reactants + parsed.products
    n_species = len(all_species)
    atoms = parsed.atoms

    rows = []
    row_labels = list(atoms)

    for atom in atoms:
        row = []
        for i, sp in enumerate(all_species):
            count = sp.composition.get(atom, 0)
            if sp.side == "product":
                count = -count
            row.append(count)
        rows.append(row)

    if parsed.is_ionic:
        charge_row = []
        for sp in all_species:
            c = sp.charge
            if sp.side == "product":
                c = -c
            charge_row.append(c)
        rows.append(charge_row)
        row_labels.append("charge")

    A = np.array(rows, dtype=float)

    steps = []

    matrix_display = _format_matrix(A, row_labels, [sp.formula for sp in all_species])
    steps.append({
        "step": 1,
        "title": "构建组成矩阵",
        "content": f"物种: {', '.join(sp.formula for sp in all_species)}\n"
                   f"行: {', '.join(row_labels)}\n"
                   f"矩阵 (反应物为正, 生成物为负):\n{matrix_display}",
        "matrix": A.tolist(),
    })

    U, S, Vt = np.linalg.svd(A)
    tol = 1e-10
    rank = np.sum(S > tol)
    null_dim = n_species - rank

    steps.append({
        "step": 2,
        "title": "计算矩阵的零空间 (SVD分解)",
        "content": f"矩阵秩: {rank}\n零空间维度: {null_dim}\n"
                   f"{'方程有唯一解' if null_dim == 1 else '零空间维度不为1'}",
    })

    if null_dim == 0:
        atoms_left = set()
        atoms_right = set()
        for sp in parsed.reactants:
            atoms_left.update(sp.composition.keys())
        for sp in parsed.products:
            atoms_right.update(sp.composition.keys())
        only_left = atoms_left - atoms_right
        only_right = atoms_right - atoms_left

        explanation = []
        if only_left:
            explanation.append(
                f"元素 {', '.join(only_left)} 只出现在反应物（左边）中，"
                f"但生成物（右边）里没有含这些元素的物质。"
                f"\n→ 请检查生成物是否漏写了某个产物。"
            )
        if only_right:
            explanation.append(
                f"元素 {', '.join(only_right)} 只出现在生成物（右边）中，"
                f"但反应物（左边）里没有含这些元素的物质。"
                f"\n→ 请检查反应物是否漏写了某个物质。"
            )
        if parsed.is_ionic and not only_left and not only_right:
            explanation.append(
                "两边的元素种类相同，但电荷无法守恒。"
                "\n→ 请检查各离子的电荷数是否写对了，"
                "或者是否遗漏了某个参与反应的离子（如 H⁺、OH⁻、e⁻）。"
            )
        if not explanation:
            explanation.append(
                "方程式两边的元素种类和数量关系存在矛盾，无法找到一组正整数系数使其配平。"
                "\n→ 常见原因：(1) 反应物或生成物写错了化学式；"
                "(2) 遗漏了某个参与反应的物质；"
                "(3) 这个反应本身不成立。"
            )

        return {
            "success": False,
            "error": "无法配平此方程式",
            "detail": "\n".join(explanation),
            "steps": steps,
        }

    null_vector = Vt[-1, :]

    if null_vector[0] < 0:
        null_vector = -null_vector

    steps.append({
        "step": 3,
        "title": "提取零空间向量",
        "content": f"原始向量: [{', '.join(f'{v:.4f}' for v in null_vector)}]",
    })

    coefficients = _to_min_integers(null_vector)

    if any(c <= 0 for c in coefficients):
        for i in range(len(coefficients)):
            coefficients[i] = abs(coefficients[i])

    steps.append({
        "step": 4,
        "title": "转换为最小整数系数",
        "content": f"系数: [{', '.join(str(c) for c in coefficients)}]\n"
                   f"对应物种: [{', '.join(sp.formula for sp in all_species)}]",
    })

    verification = _verify(parsed, coefficients, all_species)
    steps.append({
        "step": 5,
        "title": "验证原子守恒和电荷守恒",
        "content": verification,
    })

    balanced_str = _build_balanced_string(parsed, coefficients)
    species_names = [sp.formula for sp in all_species]

    return {
        "success": True,
        "balanced": balanced_str,
        "coefficients": coefficients,
        "species": species_names,
        "is_ionic": parsed.is_ionic,
        "steps": steps,
    }


def _to_min_integers(vec: np.ndarray) -> list:
    vec = np.abs(vec)
    min_val = np.min(vec[vec > 1e-10])
    normalized = vec / min_val

    int_coeffs = [int(round(v)) for v in normalized]

    for multiplier in range(1, 13):
        trial = [int(round(v * multiplier)) for v in normalized]
        if all(t > 0 for t in trial):
            check = np.array(trial, dtype=float) / multiplier
            if np.allclose(check, normalized, atol=0.01):
                int_coeffs = trial
                break

    gcd_val = reduce(gcd, [c for c in int_coeffs if c != 0])
    if gcd_val > 1:
        int_coeffs = [c // gcd_val for c in int_coeffs]

    for i in range(len(int_coeffs)):
        if int_coeffs[i] == 0:
            int_coeffs[i] = 1

    return int_coeffs




def _format_matrix(A, row_labels, col_labels):
    lines = ["       " + "  ".join(f"{c:>6}" for c in col_labels)]
    for i, row in enumerate(A):
        label = row_labels[i] if i < len(row_labels) else ""
        lines.append(f"{label:>6} [{', '.join(f'{v:>5.0f}' for v in row)}]")
    return "\n".join(lines)


def _verify(parsed, coefficients, all_species):
    lines = []
    atoms = parsed.atoms

    n_react = len(parsed.reactants)

    for atom in atoms:
        left_sum = sum(
            coefficients[i] * all_species[i].composition.get(atom, 0)
            for i in range(n_react)
        )
        right_sum = sum(
            coefficients[i] * all_species[i].composition.get(atom, 0)
            for i in range(n_react, len(all_species))
        )
        status = "✓" if left_sum == right_sum else "✗"
        lines.append(f"{atom}: {left_sum} = {right_sum} {status}")

    if parsed.is_ionic:
        left_charge = sum(
            coefficients[i] * all_species[i].charge
            for i in range(n_react)
        )
        right_charge = sum(
            coefficients[i] * all_species[i].charge
            for i in range(n_react, len(all_species))
        )
        status = "✓" if left_charge == right_charge else "✗"
        lines.append(f"电荷: {left_charge} = {right_charge} {status}")

    return "\n".join(lines)


def _build_balanced_string(parsed, coefficients):
    all_species = parsed.reactants + parsed.products
    n_react = len(parsed.reactants)

    def _fmt(idx):
        coeff = coefficients[idx]
        formula = all_species[idx].formula
        if coeff == 1:
            return formula
        return f"{coeff}{formula}"

    left_parts = [_fmt(i) for i in range(n_react)]
    right_parts = [_fmt(i) for i in range(n_react, len(all_species))]

    return " + ".join(left_parts) + " -> " + " + ".join(right_parts)
