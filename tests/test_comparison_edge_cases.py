import numpy as np

from ml_pipeline.comparison import compare_fabric_representations


def test_comparison_handles_empty_and_mismatched_vectors():
    tex_vec = np.array([0.2, 0.4, 0.6, 0.1], dtype=np.float32)
    color = {"hue_hist": [0.5, 0.5], "sat_hist": [1.0], "val_hist": [1.0]}

    res_empty = compare_fabric_representations(
        emb_a=[],
        emb_b=[],
        texture_vec_a=tex_vec,
        texture_vec_b=tex_vec,
        color_dist_a=color,
        color_dist_b=color,
    )
    assert res_empty.embedding_similarity == 0.0
    assert 0.0 <= res_empty.overall_similarity_score <= 1.0

    res_mismatch = compare_fabric_representations(
        emb_a=[1.0, 0.0],
        emb_b=[1.0, 0.0, 0.0],
        texture_vec_a=tex_vec,
        texture_vec_b=tex_vec,
        color_dist_a={},
        color_dist_b={},
        label_a="cotton",
        label_b="wool",
    )
    assert res_mismatch.embedding_similarity == 0.0
    assert "cotton" in res_mismatch.comparison_notes and "wool" in res_mismatch.comparison_notes
