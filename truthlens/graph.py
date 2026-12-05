"""Evidence graph: claim -> sub-claims <- evidence, edges coloured by stance (Graphviz DOT)."""

COLORS = {"SUPPORTED": "#4f9d73", "REFUTED": "#d1566b", "NOT_ENOUGH_INFO": "#e0a04a"}


def _esc(s, n=60):
    s = str(s).replace("\\", "/").replace('"', "'").replace("\n", " ")
    return s[:n] + ("…" if len(s) > n else "")


def to_dot(r):
    lines = ["digraph G {", "rankdir=LR;", 'bgcolor="transparent";', 'node [fontname="Helvetica", fontsize=10];',
             'edge [fontname="Helvetica", fontsize=9];']
    top = COLORS[r.effective_label]
    lines.append(f'claim [label="{_esc(r.claim, 80)}\\n{r.effective_label.replace("_", " ")} ({r.confidence:.0%})", '
                 f'shape=box, style="rounded,filled", fillcolor="{top}", fontcolor="white"];')
    used = set()
    for i, s in enumerate(r.subclaims):
        c = COLORS[s.label]
        lines.append(f'sub{i} [label="{_esc(s.text)}\\n{s.label.replace("_", " ")}", shape=ellipse, color="{c}", penwidth=2];')
        lines.append(f'claim -> sub{i} [color="{top}"];')
        for idx, stance in s.stances.items():
            if 0 <= idx < len(r.evidence):
                used.add(idx)
                col = "#4f9d73" if stance == "supports" else "#d1566b"
                lines.append(f'ev{idx} -> sub{i} [color="{col}", label="{stance}", fontcolor="{col}"];')
    for idx in sorted(used):
        e = r.evidence[idx]
        lines.append(f'ev{idx} [label="{_esc(e.title or e.url, 40)}\\ncredibility {e.credibility:.2f}", shape=note, style=filled, fillcolor="#ffffffcc", color="#d9cfe0"];')
    lines.append("}")
    return "\n".join(lines)
