from app.services.ingest import Page, chunk_pages
from app.services.retrieval import (
    Candidate,
    bm25_rank,
    reciprocal_rank_fusion,
    tokenize,
    vector_rank,
)


def test_tokenize_handles_unicode_and_stopwords():
    assert tokenize("What is the Leave policy? سياسة الإجازات") == [
        "leave",
        "policy",
        "سياسة",
        "الإجازات",
    ]


def test_bm25_prefers_relevant_chunk():
    cands = [
        Candidate(1, "Employees receive 24 days of annual leave per year."),
        Candidate(2, "The company provides a laptop and a stipend."),
        Candidate(3, "Remote work is allowed three days per week."),
    ]
    ranking = bm25_rank("how many days of annual leave", cands)
    assert ranking[0][0] == 1


def test_vector_rank_orders_by_cosine():
    ranking = vector_rank([1.0, 0.0], {1: [0.0, 1.0], 2: [0.9, 0.1], 3: [0.5, 0.5]})
    assert [cid for cid, _ in ranking] == [2, 3, 1]


def test_rrf_rewards_agreement():
    fused = reciprocal_rank_fusion([(1, 9.0), (2, 5.0)], [(2, 0.9), (3, 0.8)])
    assert fused[0][0] == 2


def test_chunking_overlaps_and_respects_pages():
    long_para = " ".join(f"Sentence number {i} about policies." for i in range(120))
    chunks = chunk_pages([Page(1, long_para), Page(2, "Short page two.")])
    assert len(chunks) > 3
    assert all(len(c.text) <= 1100 for c in chunks)
    assert chunks[-1].page == 2
    first_tail = chunks[0].text[-60:].split(" ", 1)[-1]
    assert first_tail[:20] in chunks[1].text  # overlap carried into next chunk
