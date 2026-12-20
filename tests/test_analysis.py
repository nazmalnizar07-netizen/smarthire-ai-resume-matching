from smarthire.analysis import extract_skills, analyze_match, recommend_roles


def test_extract_skills_finds_common_skills():
    found = extract_skills("I use Python, SQL, and Power BI for data analysis.")
    assert {"python", "sql", "power bi", "data analysis"}.issubset(set(found))


def test_match_reports_missing_skill():
    result = analyze_match(
        "Python developer with SQL and Git experience. Bachelor degree.",
        "Requirements: Python, SQL, Docker, Bachelor degree."
    )
    assert "python" in result["matched_skills"]
    assert "docker" in result["missing_skills"]
    assert 0 <= result["overall_score"] <= 100


def test_role_recommendations_are_sorted():
    roles = recommend_roles("Python, SQL, Excel, Power BI, data analysis, statistics")
    assert roles
    assert roles[0]["score"] >= roles[-1]["score"]
