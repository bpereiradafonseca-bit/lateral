from worldbank_pipeline.config.settings import load_pipeline_settings


def test_load_pipeline_settings_from_repo_config():
    settings = load_pipeline_settings()

    assert settings.year_start == 2018
    assert settings.year_end == 2024
    assert "USA" in settings.countries
    assert "SP.POP.TOTL" in settings.indicators
    assert settings.base_url.startswith("https://api.worldbank.org")


def test_definitions_importable():
    from worldbank_pipeline.definitions import defs

    repo = defs.get_repository_def()
    asset_keys = {key.to_user_string() for key in repo.asset_graph.get_all_asset_keys()}
    job_names = {job.name for job in repo.get_all_jobs()}

    assert "raw_world_bank_indicators" in asset_keys
    assert "prepared_country_indicators" in asset_keys
    assert "reporting_outputs" in asset_keys
    assert "world_bank_indicators_job" in job_names
