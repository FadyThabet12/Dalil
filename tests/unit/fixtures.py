"""SYNTHETIC test records: shaped like the ArabicRAGB card, NOT real dataset content."""
def rec(i, pid, text, dialect="msa", cx="simple", title=None):
    return {"id": f"r_{i}", "query": f"سؤال {i}", "query_dialect": dialect, "query_complexity": cx,
            "passage_id": pid, "passage_title": title, "passage_text": text,
            "source_url": "https://example.test/x", "source_category": "wikipedia"}

TRAIN = [rec(1, "p_a", "القاهرة عاصمة مصر وأكبر مدنها"), rec(2, "p_a", "القاهرة عاصمة مصر وأكبر مدنها", "egyptian"),
         rec(3, "p_b", "الرياض عاصمة المملكة العربية السعودية", "gulf", "multi_hop")]
TEST = [rec(4, "p_c", "بيروت عاصمة لبنان", "levantine"), rec(5, "p_b", "الرياض عاصمة المملكة العربية السعودية")]
