from icm import ICM


def test_memory_and_context(tmp_path):
    icm = ICM(str(tmp_path / "test.sqlite3"), enable_embeddings=False)
    memory_id = icm.add_memory(
        "The app uses FastAPI and SQLite.", category="project", importance=0.9
    )
    assert memory_id > 0
    found = icm.search_memory("FastAPI SQLite", limit=3)
    assert found
    result = icm.build_context(
        "What framework does the app use?",
        [{"role": "user", "content": "Continue the project."}],
        token_budget=2000,
    )
    assert result.estimated_tokens > 0
    assert result.memory_ids == [memory_id]
