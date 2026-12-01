import csv
import json
import statistics
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

BACKEND_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = Path(__file__).resolve().parent / "results"
OUT_DIR = BACKEND_DIR.parent / "Proofs" / "figures" / "scopus"
OUT_DIR.mkdir(parents=True, exist_ok=True)

P2_SUMMARY = RESULTS_DIR / "phase2b2_weighted_rrf_summary.json"
P3_SUMMARY = RESULTS_DIR / "phase3_ablation_summary.json"
P3_CSV = RESULTS_DIR / "phase3_ablation_results.csv"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "grid.color": "#E2E8F0",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
})


def make_fig1_retrieval():
    with open(P2_SUMMARY, "r", encoding="utf-8") as f:
        data = json.load(f)

    methods = [
        ("Dense-Only\n(pgvector)", data["dense_only"]),
        ("Naive RRF\n(50/50 Raw)", data["naive_rrf_50_50"]),
        ("Weighted Clean\nRRF (75/25)", data["weighted_clean_rrf_75_25"]),
        ("Weighted Clean\nRRF (80/20)", data["weighted_clean_rrf_80_20"]),
    ]

    metrics = ["hit_at_1", "hit_at_3", "hit_at_6", "mrr_at_6"]
    labels = ["Hit@1", "Hit@3", "Hit@6", "MRR@6"]
    colors = ["#0F172A", "#94A3B8", "#3B82F6", "#0D9488"]

    x = np.arange(len(metrics))
    width = 0.19

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    for i, (m_label, m_vals) in enumerate(methods):
        vals = [m_vals[k] * 100 for k in metrics]
        bars = ax.bar(x + (i - 1.5) * width, vals, width, label=m_label, color=colors[i], edgecolor="white", linewidth=0.5)
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#1E293B",
            )

    ax.set_ylabel("Score (%)", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_title("Retrieval Ablation Across 50 Real CUAD v1 Commercial Contracts", fontsize=12, fontweight="bold", pad=14, color="#0F172A")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10, fontweight="bold")
    ax.set_ylim(0, 112)
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=8.5)

    plt.tight_layout()
    out_path = OUT_DIR / "fig_scopus_1_retrieval_ablation.png"
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"✅ Saved {out_path}")


def make_fig2_agent_ablation():
    with open(P3_SUMMARY, "r", encoding="utf-8") as f:
        data = json.load(f)

    modes = [
        ("Single-LLM\nRAG Baseline", data["single_llm_rag_baseline"]),
        ("AMALDA\n(No Verifier)", data["amalda_no_verifier"]),
        ("AMALDA Full\n(+ Verifier & Trust Gate)", data["amalda_full_with_verifier_trust_gate"]),
    ]

    grounded = [m[1]["quote_groundedness"] * 100 for m in modes]
    recall = [m[1]["cuad_gt_recall"] * 100 for m in modes]
    x = np.arange(len(modes))
    width = 0.32

    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    b1 = ax.bar(x - width / 2, grounded, width, label="Quote Groundedness (%)", color="#0F172A")
    b2 = ax.bar(x + width / 2, recall, width, label="CUAD Ground-Truth Recall (%)", color="#0D9488")

    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center", va="bottom", fontsize=9, fontweight="bold", color="#1E293B",
            )

    sc_rate = data["amalda_full_with_verifier_trust_gate"]["self_correction_rate"] * 100
    tg_rate = data["amalda_full_with_verifier_trust_gate"]["trust_gate_flag_rate"] * 100
    ax.text(
        2, 104,
        f"Verifier Self-Correction: {sc_rate:.0f}% (14/50)\nTrust Gate Flags: {tg_rate:.0f}% (1/50)",
        ha="center", va="bottom", fontsize=8.5, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F1F5F9", edgecolor="#94A3B8"),
    )

    ax.set_ylabel("Percentage (%)", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_title("Multi-Agent Reasoning & Verification Ablation (N = 50 CUAD Contracts)", fontsize=12, fontweight="bold", pad=14, color="#0F172A")
    ax.set_xticks(x)
    ax.set_xticklabels([m[0] for m in modes], fontsize=9.5, fontweight="bold")
    ax.set_ylim(0, 118)
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.14), fontsize=9)

    plt.tight_layout()
    out_path = OUT_DIR / "fig_scopus_2_agent_ablation.png"
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"✅ Saved {out_path}")


def make_fig3_latency():
    m1_lat, m2_lat, m3_lat = [], [], []
    with open(P3_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            m1_lat.append(float(row["m1_latency_s"]))
            m2_lat.append(float(row["m2_latency_s"]))
            m3_lat.append(float(row["m3_latency_s"]))

    labels = ["Single-LLM\nBaseline", "AMALDA\n(No Verifier)", "AMALDA Full\n(+ Verifier & Gate)"]
    medians = [statistics.median(m1_lat), statistics.median(m2_lat), statistics.median(m3_lat)]
    means = [statistics.mean(m1_lat), statistics.mean(m2_lat), statistics.mean(m3_lat)]

    x = np.arange(len(labels))
    width = 0.32

    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    b1 = ax.bar(x - width / 2, medians, width, label="Median Latency (s)", color="#3B82F6")
    b2 = ax.bar(x + width / 2, means, width, label="Mean Latency incl. Failover (s)", color="#64748B")

    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.2f}s",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center", va="bottom", fontsize=9, fontweight="bold", color="#1E293B",
            )

    ax.set_ylabel("Turn Latency (Seconds)", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_title("End-to-End Turn Latency Profile Across Pipeline Modes (N = 50)", fontsize=12, fontweight="bold", pad=14, color="#0F172A")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5, fontweight="bold")
    ax.set_ylim(0, max(means) * 1.22)
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.14), fontsize=9)

    plt.tight_layout()
    out_path = OUT_DIR / "fig_scopus_3_latency_profile.png"
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"✅ Saved {out_path}")
    print(f"   Medians: M1={medians[0]:.2f}s | M2={medians[1]:.2f}s | M3={medians[2]:.2f}s")


if __name__ == "__main__":
    make_fig1_retrieval()
    make_fig2_agent_ablation()
    make_fig3_latency()