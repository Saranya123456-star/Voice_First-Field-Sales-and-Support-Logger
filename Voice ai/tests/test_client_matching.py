from services.client_matching import load_clients, match_client


def test_master_data_has_no_duplicate_header_row():
    clients = load_clients()
    assert len(clients) == 28
    assert not (clients["client_id"] == "client_id").any()


def test_exact_company_match():
    result = match_client("Sharma Constructions")
    assert result["status"] == "Matched"
    assert result["client_id"] == "CL001"


def test_possible_or_unknown_client():
    result = match_client("Completely Unknown Customer")
    assert result["status"] in {"Possible match", "New or unmatched"}
    assert result["client_id"] is None


def test_possible_match_does_not_assign_client_id():
    result = match_client("Reddy")
    assert result["status"] == "Possible match"
    assert result["client_id"] is None


def test_empty_name():
    assert match_client("")["status"] == "New or unmatched"
