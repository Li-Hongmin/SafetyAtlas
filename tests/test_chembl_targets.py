import json

from safetyatlas.mechanism.chembl import (
    ChEMBLClient,
    build_mechanism_url,
    build_molecule_search_url,
    build_target_url,
    ingredient_query_candidates,
    parse_mechanisms,
    parse_molecule_search,
    parse_target_gene_symbols,
)


MOLECULE_SEARCH_PAYLOAD = {
    "molecules": [
        {
            "molecule_chembl_id": "CHEMBL25",
            "pref_name": "ASPIRIN",
            "molecule_synonyms": [{"molecule_synonym": "Acetylsalicylic acid"}],
        }
    ]
}

MECHANISM_PAYLOAD = {
    "mechanisms": [
        {
            "molecule_chembl_id": "CHEMBL25",
            "target_chembl_id": "CHEMBL2094253",
            "mechanism_of_action": "Cyclooxygenase inhibitor",
            "action_type": "INHIBITOR",
            "direct_interaction": 1,
            "molecular_mechanism": 1,
        }
    ]
}

TARGET_PAYLOAD = {
    "organism": "Homo sapiens",
    "pref_name": "Cyclooxygenase",
    "target_components": [
        {
            "target_component_synonyms": [
                {"component_synonym": "COX2", "syn_type": "GENE_SYMBOL_OTHER"},
                {"component_synonym": "PTGS2", "syn_type": "GENE_SYMBOL"},
            ]
        },
        {
            "target_component_synonyms": [
                {"component_synonym": "PTGS1", "syn_type": "GENE_SYMBOL"},
            ]
        },
    ],
}


def test_chembl_url_builders_encode_query_parameters() -> None:
    assert build_molecule_search_url("acetyl salicylic acid").endswith(
        "molecule/search.json?q=acetyl+salicylic+acid&limit=5"
    )
    assert build_mechanism_url("CHEMBL25").endswith(
        "mechanism.json?molecule_chembl_id=CHEMBL25&limit=1000"
    )
    assert build_target_url("CHEMBL2094253").endswith("target/CHEMBL2094253.json")


def test_ingredient_query_candidates_include_components_and_salt_stripped_parents() -> None:
    candidates = ingredient_query_candidates(
        "abacavir sulfate; dolutegravir sodium; lamivudine"
    )

    assert candidates == [
        ("abacavir sulfate; dolutegravir sodium; lamivudine", "direct"),
        ("abacavir sulfate", "component"),
        ("abacavir", "component_parent"),
        ("dolutegravir sodium", "component"),
        ("dolutegravir", "component_parent"),
        ("lamivudine", "component"),
    ]


def test_parse_molecule_search_prefers_first_result() -> None:
    molecule = parse_molecule_search(MOLECULE_SEARCH_PAYLOAD)

    assert molecule.chembl_id == "CHEMBL25"
    assert molecule.pref_name == "ASPIRIN"


def test_parse_molecule_search_prefers_exact_pref_name_when_query_is_available() -> None:
    molecule = parse_molecule_search(
        {
            "molecules": [
                {"molecule_chembl_id": "CHEMBL_BAD", "pref_name": None},
                {"molecule_chembl_id": "CHEMBL1567", "pref_name": "SUNITINIB MALATE"},
                {"molecule_chembl_id": "CHEMBL535", "pref_name": "SUNITINIB"},
            ]
        },
        query="sunitinib malate",
    )

    assert molecule is not None
    assert molecule.chembl_id == "CHEMBL1567"


def test_parse_mechanisms_extracts_target_ids_and_action_metadata() -> None:
    mechanisms = parse_mechanisms(MECHANISM_PAYLOAD)

    assert len(mechanisms) == 1
    assert mechanisms[0].target_chembl_id == "CHEMBL2094253"
    assert mechanisms[0].action_type == "INHIBITOR"
    assert mechanisms[0].direct_interaction is True


def test_parse_target_gene_symbols_uses_human_gene_symbols_only() -> None:
    assert parse_target_gene_symbols(TARGET_PAYLOAD) == ["PTGS1", "PTGS2"]
    assert parse_target_gene_symbols({**TARGET_PAYLOAD, "organism": "Mus musculus"}) == []


def test_chembl_client_fetches_target_edges_with_injected_transport() -> None:
    responses = {
        build_molecule_search_url("aspirin"): MOLECULE_SEARCH_PAYLOAD,
        build_mechanism_url("CHEMBL25"): MECHANISM_PAYLOAD,
        build_target_url("CHEMBL2094253"): TARGET_PAYLOAD,
    }

    def transport(url: str) -> str:
        return json.dumps(responses[url])

    client = ChEMBLClient(transport=transport)
    edges = client.fetch_target_edges("aspirin")

    assert [edge.target_gene for edge in edges] == ["PTGS1", "PTGS2"]
    assert {edge.active_ingredient for edge in edges} == {"aspirin"}
    assert {edge.evidence_source for edge in edges} == {"chembl_mechanism"}
    assert all(edge.target_weight == 1.0 for edge in edges)


def test_chembl_client_falls_back_to_salt_stripped_parent_when_direct_query_has_no_edges() -> None:
    responses = {
        build_molecule_search_url("sunitinib malate"): {"molecules": []},
        build_molecule_search_url("sunitinib"): {
            "molecules": [
                {
                    "molecule_chembl_id": "CHEMBL535",
                    "pref_name": "SUNITINIB",
                }
            ]
        },
        build_mechanism_url("CHEMBL535"): {
            "mechanisms": [
                {
                    "molecule_chembl_id": "CHEMBL535",
                    "target_chembl_id": "CHEMBL203",
                    "mechanism_of_action": "Tyrosine kinase inhibitor",
                    "action_type": "INHIBITOR",
                    "direct_interaction": 1,
                    "molecular_mechanism": 1,
                }
            ]
        },
        build_target_url("CHEMBL203"): {
            "organism": "Homo sapiens",
            "target_components": [
                {
                    "target_component_synonyms": [
                        {"component_synonym": "FLT3", "syn_type": "GENE_SYMBOL"}
                    ]
                }
            ],
        },
    }

    def transport(url: str) -> str:
        return json.dumps(responses[url])

    client = ChEMBLClient(transport=transport)
    edges = client.fetch_target_edges("sunitinib malate")

    assert len(edges) == 1
    assert edges[0].active_ingredient == "sunitinib malate"
    assert edges[0].target_gene == "FLT3"
    assert edges[0].resolved_query == "sunitinib"
    assert edges[0].resolution_strategy == "parent"


def test_chembl_client_uses_exact_direct_molecule_before_parent_fallback() -> None:
    responses = {
        build_molecule_search_url("sunitinib malate"): {
            "molecules": [
                {"molecule_chembl_id": "CHEMBL_BAD", "pref_name": None},
                {
                    "molecule_chembl_id": "CHEMBL1567",
                    "pref_name": "SUNITINIB MALATE",
                },
            ]
        },
        build_mechanism_url("CHEMBL1567"): {
            "mechanisms": [
                {
                    "molecule_chembl_id": "CHEMBL1567",
                    "target_chembl_id": "CHEMBL1974",
                    "mechanism_of_action": "FLT3 inhibitor",
                    "action_type": "INHIBITOR",
                    "direct_interaction": 1,
                    "molecular_mechanism": 1,
                }
            ]
        },
        build_target_url("CHEMBL1974"): {
            "organism": "Homo sapiens",
            "target_components": [
                {
                    "target_component_synonyms": [
                        {"component_synonym": "FLT3", "syn_type": "GENE_SYMBOL"}
                    ]
                }
            ],
        },
    }

    def transport(url: str) -> str:
        return json.dumps(responses[url])

    client = ChEMBLClient(transport=transport)
    edges = client.fetch_target_edges("sunitinib malate")

    assert len(edges) == 1
    assert edges[0].molecule_chembl_id == "CHEMBL1567"
    assert edges[0].resolved_query == "sunitinib malate"
    assert edges[0].resolution_strategy == "direct"
