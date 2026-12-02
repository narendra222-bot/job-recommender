from app.skills.build import auto_aliases, is_generic
from app.skills.extract import extract_skills, summarize
from app.skills.tokenize import key_of, tokenize


def labels(tax, section, *lines):
    return {r["label"] for r in summarize(extract_skills([(section, list(lines))], tax))}


# --- tokenizer ---------------------------------------------------------------

def test_tokenizer_keeps_tech_names_whole():
    # Commas and the final full stop are not tokens.
    assert [t.text for t in tokenize("C++, C#, .NET, Node.js and scikit-learn.")] == [
        "C++", "C#", ".NET", "Node.js", "and", "scikit-learn"
    ]
    assert key_of("CI/CD") == ("ci", "/", "cd")
    assert [t.text for t in tokenize("Python/SQL")] == ["Python", "/", "SQL"]


def test_tokenizer_ignores_links_and_emails():
    assert tokenize("ravi@example.com github.com/ravi https://x.io/a") == []


# --- building the list -------------------------------------------------------

def test_generic_categories_are_dropped():
    assert is_generic("Database software")
    assert is_generic("Web browser software")
    assert is_generic("Budgeting software")
    assert not is_generic("Jupyter software")
    assert not is_generic("SAP software")
    assert not is_generic("Geographic information system GIS software")


def test_auto_aliases():
    assert "SQL" in auto_aliases("Structured query language SQL")
    assert "Excel" in auto_aliases("Microsoft Excel")
    assert {"AWS", "Amazon Web Services"} <= set(auto_aliases("Amazon Web Services AWS software"))
    assert "SageMaker" in auto_aliases("Amazon Web Services AWS SageMaker")
    assert "machine" not in auto_aliases("Computerized numerical control CNC machine software")


# --- matching ----------------------------------------------------------------

def test_basic_skills_and_aliases(tax):
    found = labels(tax, "skills", "Python, MS Excel, Power BI, K8s, AWS, scikit-learn, TF")
    assert {"Python", "Microsoft Excel", "Microsoft Power BI", "Kubernetes",
            "Amazon Web Services AWS software", "Scikit-learn", "TensorFlow"} <= found


def test_longest_match_wins(tax):
    found = labels(tax, "skills", "C++ and Machine Learning")
    assert "C++" in found and "C" not in found
    assert "Machine Learning" in found


def test_short_names_need_right_case_and_context(tax):
    assert {"R", "C", "Go"} <= labels(tax, "skills", "R, C, Go")
    # Lowercase "r" is not the R language.
    assert "R" not in labels(tax, "projects", "case study on r programming")
    # "Go" as a normal verb, even with a context word far away.
    assert "Go" not in labels(tax, "projects", "Go to market plan for a college fest, a case study on programming")
    # Next to another skill on the same line it counts.
    assert "Go" in labels(tax, "projects", "Built a CLI in Go and Python")
    # Near a context word it counts.
    assert "R" in labels(tax, "summary", "Experience with R for statistics")


def test_common_words_are_not_skills(tax):
    found = labels(tax, "summary", "I want to work fast and make an impact on the case.",
                   "B.Tech Computer Science, worked as a designer on budgeting.")
    assert not found & {"Flow Analysis Software Toolkit FAST", "Science", "Oracle Designer", "Budgeting software"}


def test_single_word_general_skills_only_in_skills_section(tax):
    assert "Writing" in labels(tax, "skills", "Writing, Critical Thinking")
    assert "Writing" not in labels(tax, "summary", "Writing code is fun")
    # Multi-word general skills count anywhere.
    assert "Critical Thinking" in labels(tax, "summary", "Good critical thinking")


def test_spelling_variants_and_false_acronyms(tax):
    found = {f.lower() for f in labels(tax, "skills", "OOPs, DBMS, OS, REST APIs")}
    assert {"object-oriented programming", "database management systems", "operating systems"} <= found
    # "MPC" in Indian education (Maths, Physics, Chemistry) is not a tool.
    assert labels(tax, "education", "Intermediate (MPC), Junior College, 2022") == set()
    # Common words in normal sentences are not tools.
    assert labels(tax, "summary", "Solving real world problems with technology") == set()


def test_new_ai_terms(tax):
    found = labels(tax, "summary", "Interested in Gen AI, LLMs, NLP and RAG")
    assert {"Generative AI", "Large Language Models", "Natural Language Processing",
            "Retrieval-Augmented Generation"} <= found


def test_blocked_and_contact_lines(tax):
    mentions = extract_skills([("header", ["github.com/ravi | LinkedIn"]), ("skills", ["LinkedIn"])], tax)
    assert mentions == []


def test_evidence_is_kept(tax):
    rows = summarize(extract_skills([("skills", ["Python, Docker"]), ("projects", ["Used Docker"])], tax))
    docker = next(r for r in rows if r["label"] == "Docker")
    assert docker["count"] == 2
    assert docker["sections"] == ["skills", "projects"]
    assert docker["evidence"][1]["matched"] == "Docker"
    assert docker["evidence"][1]["line"] == 1
