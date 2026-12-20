from datetime import datetime, timezone


def build_report(result: dict) -> bytes:
    lines = [
        "SMARTHIRE AI - RESUME MATCH REPORT",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        f"Overall compatibility: {result['overall_score']}%",
        f"Skill coverage: {result['skill_score']}%",
        f"Semantic similarity: {result['semantic_score']}%",
        f"Experience signal: {result['experience_score']}%",
        f"Semantic method: {result['semantic_method']}",
        "",
        "INTERPRETATION",
        result["interpretation"],
        "",
        "MATCHED SKILLS",
        *[f"- {skill}" for skill in result["matched_skills"]],
        "",
        "POTENTIAL SKILL GAPS",
        *[f"- {skill}" for skill in result["missing_skills"]],
        "",
        "RECOMMENDATIONS",
        *[f"- {item}" for item in result["recommendations"]],
        "",
        "Disclaimer: This is an educational heuristic, not an actual ATS score, hiring prediction, or substitute for human review.",
    ]
    return "\n".join(lines).encode("utf-8")
