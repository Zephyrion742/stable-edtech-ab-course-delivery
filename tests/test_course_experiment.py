from src.course_experiment import CourseRequest, assign_variant, build_course_result


def test_same_learner_stays_in_the_same_course_variant():
    request = CourseRequest("learner-17", "python-basics", "2026-11-15T17:00:00Z", "course-delivery")
    first = build_course_result(request)
    second = build_course_result(request)

    assert first.variant == second.variant
    assert first.delivery_mode == ("guided" if first.variant == "A" else "self_paced")
    assert first.educator_report.endswith("due 2026-11-15T17:00:00Z")


def test_flag_key_is_part_of_the_assignment_space():
    assert assign_variant("learner-17", "course-delivery") != assign_variant("learner-17", "quiz-format-0")
