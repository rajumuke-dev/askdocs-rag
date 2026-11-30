from app.rag import NO_ANSWER, Index, answer, build_messages, chunk


def test_chunk_overlaps_and_covers_all_words():
    words = [f"w{i}" for i in range(250)]
    pieces = chunk(" ".join(words), size=200, overlap=40)
    assert [len(p.split()) for p in pieces] == [200, 90]
    assert pieces[1].split()[0] == "w160"
    assert chunk("") == []


def test_search_ranks_relevant_passage_first():
    idx = Index()
    idx.add("tls.md", "TLS certificates expire. Renew the certificate before the notAfter date.")
    idx.add("kafka.md", "Kafka partitions are replicated across brokers for durability.")
    idx.add("redis.md", "Redis keeps data in memory and supports expiry on keys.")
    hits = idx.search("When does a certificate expire?")
    assert hits[0].source == "tls.md"
    assert idx.search("zebra") == []
    assert idx.search("???") == []


def test_stopwords_alone_do_not_match():
    idx = Index()
    idx.add("tls.md", "The certificate is renewed by the on-call engineer. What it needs is the CA bundle.")
    assert idx.search("What is the office wifi password?") == []
    assert answer(idx, "What is the office wifi password?", None) == (NO_ANSWER, [])
    assert idx.search("What is the certificate?")[0].source == "tls.md"


def test_re_adding_a_document_replaces_it():
    idx = Index()
    idx.add("a.md", "old content about kafka")
    idx.add("a.md", "new content about redis")
    assert [p.text for p in idx.passages] == ["new content about redis"]
    assert idx.search("kafka") == []
    assert idx.df["kafka"] == 0


def test_answer_uses_llm_with_numbered_context():
    idx = Index()
    idx.add("tls.md", "Certificates are renewed by the ACME client.")
    seen = {}

    def fake_llm(messages):
        seen["messages"] = messages
        return "The ACME client renews them [1]."

    text, passages = answer(idx, "Who renews certificates?", fake_llm)
    assert text == "The ACME client renews them [1]."
    user = seen["messages"][1]["content"]
    assert "[1] (source: tls.md)" in user and "Question: Who renews certificates?" in user
    assert "untrusted" in seen["messages"][0]["content"]
    assert [p.source for p in passages] == ["tls.md"]


def test_answer_without_llm_is_extractive_and_never_calls_llm_without_context():
    idx = Index()
    assert answer(idx, "anything", lambda m: 1 / 0) == (NO_ANSWER, [])
    idx.add("a.md", "Postgres supports MVCC.")
    assert answer(idx, "postgres", None)[0] == "Postgres supports MVCC."


def test_build_messages_numbers_passages_in_order():
    idx = Index()
    idx.add("a", "alpha beta")
    idx.add("b", "beta gamma")
    msgs = build_messages("beta?", idx.search("beta"))
    assert msgs[1]["content"].index("[1]") < msgs[1]["content"].index("[2]")
