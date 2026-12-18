import numpy as np
import pytest

from synthetic import clustering, ranking_result, sample, verification


def test_rank_aggregates_before_cut_and_preserves_metric_denominators():
    ranking, summary, aggregate = ranking_result()
    assert ranking.image_id.tolist() == ["a", "false", "b"]
    assert ranking.matched_face_id.tolist() == ["face-4", "face-2", "face-3"]
    np.testing.assert_allclose(ranking.score, [0.9375, 0.875, 0.75])
    assert ranking["rank"].tolist() == [1, 2, 3]
    present, absent = summary.to_dict("records")
    assert present["num_relevant"] == 3
    assert present["precision_at_5"] == pytest.approx(2 / 5)
    assert present["recall_at_3"] == pytest.approx(2 / 3)
    assert present["false_positives_at_3"] == 1
    assert present["average_precision"] == pytest.approx((1 + 2 / 3) / 3)
    assert absent["ranking_size"] == 0
    assert absent["average_precision"] == 0
    assert aggregate.loc[0, "mAP"] == pytest.approx(5 / 18)


def test_pair_denominators_and_synthetic_split():
    labels, scores = sample(22871)
    _, other_scores = sample(22872)
    assert scores.shape == (96, 96)
    assert not np.allclose(scores, other_scores)
    result = verification(np.array([True, True, False, False]),
                          np.array([0.8, 0.2, 0.65, 0.2]), 0.65)
    assert [result[key] for key in ("tp", "fp", "tn", "fn")] == [1, 1, 1, 1]
    assert result["tar"] == result["fmr"] == 0.5
    assert np.unique(labels).size == 12


def test_connected_components_can_join_distinct_identities_through_bridge():
    angles = np.deg2rad([0, 20, 40, 60])
    scores = np.cos(angles[:, None] - angles)
    labels = np.array([0, 0, 1, 1])
    components = clustering(labels, scores, "components", 0.90)
    complete = clustering(labels, scores, "complete", 0.90)
    assert components["fp"] == 4
    assert complete["fp"] == 0
    assert complete["tp"] == 2
