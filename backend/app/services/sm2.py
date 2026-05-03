from datetime import date, timedelta


def apply_review(
    easiness_factor: float,
    repetitions: int,
    review_interval: int,
    is_correct: bool,
) -> tuple[float, int, int, date]:
    if is_correct:
        repetitions += 1
        if repetitions == 1:
            review_interval = 1
        elif repetitions == 2:
            review_interval = 3
        else:
            review_interval = max(1, int(round(review_interval * easiness_factor)))
        easiness_factor += 0.1
    else:
        repetitions = 0
        review_interval = 1
        easiness_factor = max(1.3, easiness_factor - 0.2)

    next_review_date = date.today() + timedelta(days=review_interval)
    return easiness_factor, repetitions, review_interval, next_review_date
