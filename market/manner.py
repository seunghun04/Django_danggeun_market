"""
매너온도 계산 (당근마켓 방식을 단순화)

- 모든 사용자는 36.5℃에서 시작
- 받은 거래 후기에 따라 오르내림 (최고예요 +0.5 / 좋아요 +0.2 / 별로예요 -0.5)
- DB에 따로 저장하지 않고 후기로 매번 계산 → 숫자가 어긋날 일이 없음
"""

from django.db.models import Count

BASE_TEMPERATURE = 36.5

RATING_DELTA = {
    "best": 0.5,
    "good": 0.2,
    "bad": -0.5,
}

GOOD_TAGS = [
    ("time", "시간 약속을 잘 지켜요"),
    ("kind", "친절하고 매너가 좋아요"),
    ("fast", "응답이 빨라요"),
    ("desc", "상품 상태가 설명과 같아요"),
    ("price", "좋은 가격에 거래했어요"),
    ("free", "나눔을 해주셨어요"),
]

BAD_TAGS = [
    ("late", "약속 시간을 안 지켜요"),
    ("rude", "불친절해요"),
    ("slow", "응답이 너무 느려요"),
    ("diff", "상품 상태가 설명과 달라요"),
    ("nego", "무리하게 가격을 깎아요"),
]

TAG_LABELS = dict(GOOD_TAGS + BAD_TAGS)
GOOD_CODES = {code for code, _ in GOOD_TAGS}
BAD_CODES = {code for code, _ in BAD_TAGS}


def temperature_face(temp):
    if temp >= 50:
        return "🔥"
    if temp >= 40:
        return "😄"
    if temp >= 36.5:
        return "😊"
    if temp >= 30:
        return "🙂"
    return "😟"


def manner_info(user):
    """사용자의 매너온도와 받은 칭찬 순위"""

    from .models import TradeReview

    reviews = TradeReview.objects.filter(reviewee=user)

    counts = {
        row["rating"]: row["n"]
        for row in reviews.values("rating").annotate(n=Count("id"))
    }

    temp = BASE_TEMPERATURE + sum(
        RATING_DELTA.get(rating, 0) * n
        for rating, n in counts.items()
    )
    temp = round(max(0.0, min(99.0, temp)), 1)

    # 가장 많이 받은 칭찬 TOP 3
    tag_counter = {}
    for tags in reviews.values_list("tags", flat=True):
        for code in tags.split(","):
            if code in GOOD_CODES:
                tag_counter[code] = tag_counter.get(code, 0) + 1

    top_tags = sorted(tag_counter.items(), key=lambda kv: -kv[1])[:3]

    return {
        "temperature": temp,
        "face": temperature_face(temp),
        "percent": temp,  # 막대 길이 (0~99)
        "review_count": sum(counts.values()),
        "best_count": counts.get("best", 0),
        "good_count": counts.get("good", 0),
        "bad_count": counts.get("bad", 0),
        "top_tags": [(TAG_LABELS[c], n) for c, n in top_tags],
    }
