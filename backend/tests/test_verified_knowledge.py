import os
import json
import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch


BACKEND_DIR = Path(__file__).resolve().parents[1]
os.environ.setdefault("SECRET_KEY", "verified-knowledge-tests")
sys.path.insert(0, str(BACKEND_DIR))

import app as agrocare


class FakeModel:
    def __init__(self, response_text):
        self.response_text = response_text
        self.contents = None

    def generate_content(self, model, contents):
        self.contents = contents
        return type("Response", (), {"text": self.response_text})()


class FakeCursor:
    def __init__(self):
        self.query = ""
        self.params = ()
        self.statements = []

    def execute(self, query, params=()):
        self.query = query
        self.params = params
        self.statements.append((query, params))

    def fetchall(self):
        return []

    def fetchone(self):
        return None

    def close(self):
        pass


class FakeConnection:
    def __init__(self):
        self.fake_cursor = FakeCursor()

    def cursor(self, dictionary=False):
        return self.fake_cursor

    def is_connected(self):
        return True

    def close(self):
        pass


class AdminKnowledgeCursor(FakeCursor):
    def __init__(self):
        super().__init__()
        self.statements = []
        self.lastrowid = 23
        self.rowcount = 1
        self.selected_id = None

    def execute(self, query, params=()):
        self.query = query
        self.params = params
        self.statements.append((query, params))
        if query.startswith("SELECT id FROM verified_agro_knowledge"):
            self.selected_id = {"id": params[0]} if params[0] == 23 else None

    def fetchone(self):
        return self.selected_id


class AdminKnowledgeConnection(FakeConnection):
    def __init__(self):
        self.fake_cursor = AdminKnowledgeCursor()
        self.committed = False

    def commit(self):
        self.committed = True


class DocumentIngestionCursor(FakeCursor):
    def __init__(self):
        super().__init__()
        self.statements = []
        self.lastrowid = 91
        self.rowcount = 1

    def execute(self, query, params=()):
        self.query = query
        self.params = params
        self.statements.append((query, params))

    def executemany(self, query, params):
        self.statements.append((query, list(params)))


class RetrieverCursor(FakeCursor):
    def __init__(self, result_sets):
        super().__init__()
        self.result_sets = list(result_sets)

    def fetchall(self):
        return self.result_sets.pop(0)


class DocumentIngestionConnection(FakeConnection):
    def __init__(self):
        self.fake_cursor = DocumentIngestionCursor()
        self.committed = False
        self.rolled_back = False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


class VerifiedKnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.original_client = agrocare.gemini_client
        self.original_available = agrocare.GEMINI_AVAILABLE

    def tearDown(self):
        agrocare.gemini_client = self.original_client
        agrocare.GEMINI_AVAILABLE = self.original_available

    def test_missing_evidence_returns_required_abstention(self):
        model = FakeModel("This should not be used.")
        agrocare.gemini_client = type("Client", (), {
            "models": model,
        })()
        agrocare.GEMINI_AVAILABLE = True

        with patch.object(agrocare, "retrieve_verified_knowledge", return_value=[]):
            reply = agrocare.generate_response(
                crop="Rice",
                issue="disease",
                user_message="Rice disease treatment",
            )

        self.assertEqual(reply["answer"], agrocare.VERIFIED_INFO_ABSTENTION)
        self.assertEqual(reply["confidence"], "insufficient_evidence")
        self.assertIsNone(model.contents)

    def test_retrieval_requires_verified_source_metadata(self):
        connection = FakeConnection()
        with (
            patch.object(agrocare, "get_db_connection", return_value=connection),
            patch.object(agrocare, "ensure_app_schema"),
            patch.object(
                agrocare, "embed_texts",
                return_value=[[0.0] * agrocare.KNOWLEDGE_EMBEDDING_DIMENSIONS],
            ),
        ):
            self.assertEqual(
                agrocare.retrieve_verified_knowledge("rice blast", "Rice"),
                [],
            )

        queries = "\n".join(query for query, _ in connection.fake_cursor.statements)
        self.assertIn("is_verified = 1", queries)
        self.assertIn("verified_by IS NOT NULL", queries)
        self.assertIn("verified_at IS NOT NULL", queries)
        self.assertIn("source_title IS NOT NULL", queries)
        self.assertIn("publisher IS NOT NULL", queries)
        self.assertTrue(connection.fake_cursor.params)

    def test_semantic_retrieval_finds_cross_language_match(self):
        vector = [1.0] + [0.0] * (agrocare.KNOWLEDGE_EMBEDDING_DIMENSIONS - 1)
        document = {
            "id": 8,
            "crop_name": "Maize",
            "topic": "Leaf disease",
            "keywords": None,
            "content": "Verified source passage about crop symptoms.",
            "source_title": "Official crop advisory",
            "authors": "Research team",
            "publisher": "Agricultural University",
            "publication_year": 2023,
            "page_number": 14,
            "source_url": "https://example.org/advisory",
            "language_code": "en",
            "embedding": json.dumps(vector),
        }
        connection = FakeConnection()
        connection.fake_cursor = RetrieverCursor([[], [document], []])
        query = "తెలుగు రైతు పంట సమస్య"
        with (
            patch.object(agrocare, "get_db_connection", return_value=connection),
            patch.object(agrocare, "ensure_app_schema"),
            patch.object(agrocare, "embed_texts", return_value=[vector]),
        ):
            evidence = agrocare.retrieve_verified_knowledge(query)

        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0]["source_title"], "Official crop advisory")
        self.assertEqual(evidence[0]["page_number"], 14)
        self.assertEqual(evidence[0]["_semantic_score"], 1.0)

    def test_explicit_crop_retrieval_excludes_other_and_unlabelled_crops(self):
        vector = [1.0] + [0.0] * (agrocare.KNOWLEDGE_EMBEDDING_DIMENSIONS - 1)
        documents = [
            {
                "id": 1,
                "crop_name": " rice ",
                "topic": "Leaf yellowing",
                "content": "Verified Rice yellowing evidence.",
                "source_title": "Rice advisory",
                "publisher": "Agricultural University",
                "embedding": json.dumps(vector),
            },
            {
                "id": 2,
                "crop_name": "Maize",
                "topic": "Leaf yellowing",
                "content": "Verified Maize yellowing evidence.",
                "source_title": "Maize advisory",
                "publisher": "Agricultural University",
                "embedding": json.dumps(vector),
            },
            {
                "id": 3,
                "crop_name": None,
                "topic": "Leaf yellowing",
                "content": "Verified crop yellowing evidence.",
                "source_title": "General advisory",
                "publisher": "Agricultural University",
                "embedding": json.dumps(vector),
            },
        ]
        connection = FakeConnection()
        connection.fake_cursor = RetrieverCursor([documents, [], []])
        with (
            patch.object(agrocare, "get_db_connection", return_value=connection),
            patch.object(agrocare, "ensure_app_schema"),
            patch.object(agrocare, "embed_texts", return_value=[vector]),
        ):
            evidence = agrocare.retrieve_verified_knowledge("rice yellowing", "RICE")

        self.assertEqual([item["source_title"] for item in evidence], ["Rice advisory"])

    def test_tomato_yellowing_queries_normalize_and_retrieve_by_keyword(self):
        source = {
            "id": 31,
            "crop_name": "Tomato",
            "topic": "Leaf symptoms",
            "keywords": "yellow leaves, yellowing, chlorosis",
            "content": "Tomato leaves may show yellowing.",
            "source_title": "Verified agricultural publication",
            "authors": None,
            "publisher": "Agricultural University",
            "publication_year": 2024,
            "page_number": 8,
            "source_url": None,
            "language_code": "en",
            "embedding": None,
        }
        questions = (
            "my tomato leaves are turning yellow",
            "tomato leaf yellowing",
            "yellow leaves in tomato",
            "tomato leaves becoming yellow",
            "ಟೊಮೆಟೊ ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತಿವೆ",
            "టమాటా ఆకులు పసుపు రంగులోకి మారుతున్నాయి",
        )
        for question in questions:
            with self.subTest(question=question):
                connection = FakeConnection()
                connection.fake_cursor = RetrieverCursor([[source], []])
                with (
                    patch.object(agrocare, "get_db_connection", return_value=connection),
                    patch.object(agrocare, "ensure_app_schema"),
                    patch.object(agrocare, "GEMINI_AVAILABLE", False),
                ):
                    evidence = agrocare.retrieve_verified_knowledge(
                        question,
                        agrocare.extract_crop(question),
                    )

                self.assertEqual(
                    agrocare.normalize_agricultural_query(question),
                    "tomato leaf yellowing",
                )
                self.assertEqual(agrocare.extract_crop(question), "Tomato")
                self.assertEqual(len(evidence), 1)
                self.assertEqual(evidence[0]["source_title"], source["source_title"])
                self.assertEqual(evidence[0]["_keyword_matches"], ["yellowing"])

    def test_retrieval_diagnostics_explain_empty_local_database(self):
        diagnostics = {}
        with patch.object(agrocare, "GEMINI_AVAILABLE", False):
            evidence = agrocare.retrieve_verified_knowledge(
                "Why are my tomato leaves turning yellow?",
                diagnostics=diagnostics,
            )

        self.assertEqual(evidence, [])
        self.assertEqual(diagnostics["normalized_question"], "tomato leaf yellowing")
        self.assertEqual(diagnostics["detected_crop"], "Tomato")
        self.assertEqual(diagnostics["retrieved_document_count"], 0)
        self.assertEqual(diagnostics["verified_source_counts"]["manual_records"], 0)
        self.assertEqual(diagnostics["verified_source_counts"]["documents"], 0)
        self.assertEqual(diagnostics["verified_source_counts"]["document_chunks"], 0)
        self.assertIn("No verified agricultural sources", diagnostics["abstention_reason"])

    def test_live_authorized_tomato_source_retrieval_and_citation(self):
        diagnostics = {}
        try:
            evidence = agrocare.retrieve_verified_knowledge(
                "Why are my tomato leaves turning yellow?",
                "Tomato",
                diagnostics=diagnostics,
            )
        except agrocare.KnowledgeDatabaseUnavailable as error:
            self.skipTest(f"Local MySQL is not available for the source integration test: {error}")
        if not evidence:
            self.skipTest(
                "No verified tomato-yellowing source is loaded: "
                + diagnostics.get("abstention_reason", "no evidence retrieved")
            )

        model = FakeModel("The retrieved agricultural source supports this answer [S1].")
        agrocare.gemini_client = type("Client", (), {"models": model})()
        agrocare.GEMINI_AVAILABLE = True
        with patch.object(agrocare, "observe_image_symptoms", return_value=""):
            answer = agrocare.generate_response(
                crop="Tomato",
                issue="yellowing",
                user_message="Why are my tomato leaves turning yellow?",
            )

        self.assertEqual(answer["confidence"], "sufficient_evidence")
        self.assertIn("[S1]", answer["answer"])
        self.assertTrue(answer["evidence"])
        self.assertTrue(answer["evidence"][0]["source_title"])
        self.assertIn("yellowing", evidence[0]["_keyword_matches"])

    def test_response_is_grounded_and_lists_retrieved_source(self):
        model = FakeModel("The evidence supports this response [S1].")
        agrocare.gemini_client = type("Client", (), {
            "models": model,
        })()
        agrocare.GEMINI_AVAILABLE = True
        evidence = [{
            "crop_name": "Rice",
            "topic": "Disease symptoms",
            "content": "Verified evidence text.",
            "source_title": "Verified source title",
            "authors": "Named author",
            "publisher": "Agricultural University",
            "publication_year": 2024,
            "page_number": 7,
            "source_url": None,
        }]

        with patch.object(
            agrocare, "retrieve_verified_knowledge", return_value=evidence
        ):
            reply = agrocare.generate_response(
                crop="Rice",
                issue="disease",
                user_message="Rice disease symptoms",
            )

        prompt = model.contents[0]
        self.assertIn("Verified evidence text.", prompt)
        self.assertIn("ONLY from the verified database evidence", prompt)
        self.assertIn("[S1]", reply["answer"])
        self.assertEqual(reply["evidence"][0]["source_title"], "Verified source title")
        self.assertEqual(reply["evidence"][0]["author"], "Named author")
        self.assertEqual(reply["evidence"][0]["page"], 7)
        self.assertEqual(reply["evidence"][0]["publication_year"], 2024)
        self.assertEqual(reply["confidence"], "sufficient_evidence")

    def test_unknown_model_citations_are_removed(self):
        model = FakeModel("Evidence supports this [S1], plus invented [S99].")
        agrocare.gemini_client = type("Client", (), {"models": model})()
        agrocare.GEMINI_AVAILABLE = True
        evidence = [{
            "crop_name": "Rice",
            "topic": "Disease symptoms",
            "content": "Verified evidence text.",
            "source_title": "Verified source title",
            "publisher": "Agricultural University",
            "publication_year": 2024,
            "source_url": None,
        }]

        with patch.object(
            agrocare, "retrieve_verified_knowledge", return_value=evidence
        ):
            reply = agrocare.generate_response(
                crop="Rice",
                issue="disease",
                user_message="Rice disease symptoms",
            )

        self.assertIn("[S1]", reply["answer"])
        self.assertNotIn("[S99]", reply["answer"])
        self.assertEqual(reply["confidence"], "sufficient_evidence")

    def test_image_without_matching_evidence_abstains(self):
        with (
            patch.object(agrocare, "observe_image_symptoms", return_value="Yellow spots on leaves."),
            patch.object(agrocare, "retrieve_verified_knowledge", return_value=[]) as retrieve,
        ):
            reply = agrocare.generate_response(
                crop="Crop",
                issue="unknown",
                user_message="",
                image_file=object(),
            )

        self.assertEqual(reply["answer"], agrocare.VERIFIED_INFO_ABSTENTION)
        self.assertIn("Yellow spots on leaves.", retrieve.call_args.args[0])

    def test_chat_route_returns_abstention_when_database_has_no_evidence(self):
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["user_id"] = 42
        with (
            patch.object(agrocare, "retrieve_verified_knowledge", return_value=[]),
            patch.object(agrocare, "log_chat"),
        ):
            response = client.post(
                "/chat",
                json={"message": "Rice disease treatment", "language": "en-IN"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["answer"],
            agrocare.VERIFIED_INFO_ABSTENTION,
        )

    def test_session_route_reports_authentication_and_logout_clears_session(self):
        client = agrocare.app.test_client()

        response = client.get("/api/session")
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.get_json()["authenticated"])

        with client.session_transaction() as browser_session:
            browser_session["user_id"] = 42
            browser_session["username"] = "farmer"

        response = client.get("/api/session")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "authenticated": True,
            "username": "farmer",
        })

        response = client.post("/api/logout")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        self.assertEqual(client.get("/api/session").status_code, 401)

    def test_recommend_route_uses_selected_language_and_grounded_pipeline(self):
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["user_id"] = 42
        expected = {
            "success": True,
            "answer": agrocare.VERIFIED_INFO_ABSTENTION,
            "evidence": [],
            "confidence": "insufficient_evidence",
        }
        with patch.object(
            agrocare, "generate_response", return_value=expected
        ) as generate:
            response = client.post("/recommend", json={
                "soil": "black",
                "season": "rabi",
                "language": "kn",
            })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), expected)
        self.assertEqual(generate.call_args.kwargs["language"], "kn-IN")
        self.assertIn("black soil", generate.call_args.kwargs["user_message"])
        self.assertIn("Rabi", generate.call_args.kwargs["user_message"])

    def test_recommend_route_rejects_invalid_input_types(self):
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["user_id"] = 42

        for payload in (
            {"soil": [], "season": "rabi"},
            {"soil": "black", "season": {}},
            {"soil": "black", "season": "rabi", "language": "fr"},
        ):
            with self.subTest(payload=payload):
                response = client.post("/recommend", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.get_json()["success"])

    def test_admin_retrieval_diagnostics_returns_normalized_query_and_reason(self):
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
            browser_session["admin_username"] = "reviewer"
        diagnostic = {
            "normalized_question": "tomato leaf yellowing",
            "detected_crop": "Tomato",
            "verified_source_counts": {
                "manual_records": 0,
                "documents": 0,
                "document_chunks": 0,
                "chunks_with_embeddings": 0,
            },
            "candidate_count": 0,
            "retrieved_document_count": 0,
            "retrieval_results": [],
            "abstention_reason": "No verified agricultural sources are loaded.",
        }
        with patch.object(
            agrocare, "retrieve_verified_knowledge", return_value=[]
        ) as retrieve:
            retrieve.side_effect = lambda *args, **kwargs: (
                kwargs["diagnostics"].update(diagnostic) or []
            )
            response = client.post(
                "/admin/knowledge/diagnostics",
                json={"question": "Why are my tomato leaves turning yellow?"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["normalized_question"],
            "tomato leaf yellowing",
        )
        self.assertEqual(
            response.get_json()["abstention_reason"],
            diagnostic["abstention_reason"],
        )
        self.assertEqual(retrieve.call_args.kwargs["limit"], 10)

    def test_admin_retrieval_diagnostics_rejects_invalid_question(self):
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
            browser_session["admin_username"] = "reviewer"
        response = client.post(
            "/admin/knowledge/diagnostics",
            json={"question": ""},
        )
        self.assertEqual(response.status_code, 400)

    def test_admin_can_create_pending_record_only(self):
        client = agrocare.app.test_client()
        connection = AdminKnowledgeConnection()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
            browser_session["admin_username"] = "reviewer"
        with (
            patch.object(agrocare, "get_db_connection", return_value=connection),
            patch.object(agrocare, "ensure_app_schema"),
        ):
            response = client.post("/admin/knowledge", json={
                "crop_name": "Rice",
                "topic": "Disease symptoms",
                "keywords": "spots, lesions",
                "content": "Evidence from the publication.",
                "source_title": "Official publication",
                "publisher": "Agricultural University",
                "publication_year": 2024,
                "source_url": "https://example.org/advisory",
                "language_code": "en",
                "is_verified": True,
            })

        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.get_json()["is_verified"])
        self.assertTrue(connection.committed)
        insert_query, insert_params = connection.fake_cursor.statements[0]
        self.assertIn("0, NULL, NULL", insert_query)
        self.assertNotIn(True, insert_params)

    def test_admin_verification_records_reviewer_identity(self):
        client = agrocare.app.test_client()
        connection = AdminKnowledgeConnection()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
            browser_session["admin_username"] = "reviewer"
        with (
            patch.object(agrocare, "get_db_connection", return_value=connection),
            patch.object(agrocare, "ensure_app_schema"),
        ):
            response = client.put(
                "/admin/knowledge/23/verification",
                json={"is_verified": True},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["is_verified"], True)
        update_query, update_params = connection.fake_cursor.statements[-1]
        self.assertIn("CURRENT_TIMESTAMP", update_query)
        self.assertEqual(update_params, (1, "reviewer", 1, 23))
        self.assertTrue(connection.committed)

    def test_admin_source_url_rejects_non_http_schemes(self):
        client = agrocare.app.test_client()
        connection = AdminKnowledgeConnection()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
        with (
            patch.object(agrocare, "get_db_connection", return_value=connection),
            patch.object(agrocare, "ensure_app_schema"),
        ):
            response = client.post("/admin/knowledge", json={
                "topic": "Irrigation",
                "content": "Evidence.",
                "source_title": "Source",
                "publisher": "Publisher",
                "source_url": "javascript:alert(1)",
            })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(len(connection.fake_cursor.statements), 0)

    def test_knowledge_management_requires_admin_session(self):
        response = agrocare.app.test_client().get("/admin/knowledge")
        self.assertEqual(response.status_code, 401)

    def test_selected_kannada_and_telugu_languages_are_preserved(self):
        for language in ("kn-IN", "te-IN"):
            with self.subTest(language=language):
                with patch.object(agrocare, "retrieve_verified_knowledge", return_value=[]):
                    result = agrocare.generate_response(
                        crop="Crop",
                        issue="general",
                        language=language,
                        user_message="ಕೃಷಿ question" if language == "kn-IN" else "పంట question",
                    )
                self.assertEqual(result["language"], language.split("-")[0])
                self.assertEqual(result["confidence"], "insufficient_evidence")
                self.assertTrue(result["answer"])

    def test_pesticide_question_without_evidence_abstains(self):
        with patch.object(agrocare, "retrieve_verified_knowledge", return_value=[]):
            result = agrocare.generate_response(
                crop="Tomato",
                issue="pest",
                user_message="What pesticide and dose should I use for tomato?",
            )
        self.assertEqual(result["answer"], agrocare.VERIFIED_INFO_ABSTENTION)
        self.assertEqual(result["evidence"], [])

    def test_generation_failure_is_not_reported_as_missing_evidence(self):
        class FailingModel:
            def generate_content(self, model, contents):
                raise RuntimeError("model unavailable")

        agrocare.gemini_client = type("Client", (), {
            "models": FailingModel(),
        })()
        agrocare.GEMINI_AVAILABLE = True
        evidence = [{
            "crop_name": "Rice",
            "topic": "Disease",
            "content": "Verified source passage.",
            "source_title": "Verified publication",
            "publisher": "Public university",
            "publication_year": 2022,
            "page_number": 12,
            "source_url": None,
            "language_code": "en",
        }]
        with patch.object(
            agrocare, "retrieve_verified_knowledge", return_value=evidence
        ):
            result = agrocare.generate_response(
                crop="Rice",
                issue="disease",
                user_message="Rice disease",
            )
        self.assertEqual(result["confidence"], "answer_generation_unavailable")
        self.assertEqual(result["evidence"], [])
        self.assertEqual(result["answer"], agrocare.VERIFIED_INFO_ABSTENTION)

    def test_citation_without_retrieved_support_forces_abstention(self):
        model = FakeModel("Use this unsupported recommendation [S99].")
        agrocare.gemini_client = type("Client", (), {"models": model})()
        agrocare.GEMINI_AVAILABLE = True
        evidence = [{
            "crop_name": "Rice",
            "topic": "Disease",
            "content": "Verified source passage.",
            "source_title": "Verified publication",
            "publisher": "Public university",
            "publication_year": 2022,
            "page_number": 12,
            "source_url": None,
            "language_code": "en",
        }]
        with patch.object(
            agrocare, "retrieve_verified_knowledge", return_value=evidence
        ):
            result = agrocare.generate_response(
                crop="Rice",
                issue="disease",
                user_message="Rice disease",
            )
        self.assertEqual(result["answer"], agrocare.VERIFIED_INFO_ABSTENTION)
        self.assertEqual(result["evidence"], [])
        self.assertEqual(result["confidence"], "citation_validation_failed")

    def test_unsupported_pesticide_dose_is_withheld(self):
        model = FakeModel("Use 5 ml/L pesticide [S1].")
        agrocare.gemini_client = type("Client", (), {"models": model})()
        agrocare.GEMINI_AVAILABLE = True
        evidence = [{
            "crop_name": "Rice",
            "topic": "Pesticide application",
            "content": "The label states an application rate of 2 ml/L.",
            "source_title": "Verified pesticide label",
            "authors": None,
            "publisher": "Government agency",
            "publication_year": 2024,
            "page_number": 2,
            "source_url": None,
            "language_code": "en",
        }]
        with patch.object(
            agrocare, "retrieve_verified_knowledge", return_value=evidence
        ):
            result = agrocare.generate_response(
                crop="Rice",
                issue="pest",
                user_message="What pesticide dose should I use?",
            )

        self.assertEqual(result["answer"], agrocare.VERIFIED_INFO_ABSTENTION)
        self.assertEqual(result["evidence"], [])
        self.assertEqual(result["confidence"], "answer_validation_failed")

    def test_equivalent_quantity_units_are_supported(self):
        evidence = [{
            "content": "Use 2.5 litres per hectare.",
        }]

        self.assertTrue(agrocare.answer_quantities_are_supported(
            "Apply 2.5 L/ha.",
            evidence,
        ))

    def test_decimal_comma_quantity_is_supported(self):
        evidence = [{
            "content": "Apply 2,5 ml per litre.",
        }]

        self.assertTrue(agrocare.answer_quantities_are_supported(
            "The rate is 2.5 milliliters/L.",
            evidence,
        ))

    def test_text_ingestion_chunks_and_persists_unverified_document(self):
        client = agrocare.app.test_client()
        first_connection = DocumentIngestionConnection()
        second_connection = DocumentIngestionConnection()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
            browser_session["admin_username"] = "reviewer"
        with (
            patch.object(
                agrocare, "get_db_connection",
                side_effect=[first_connection, second_connection],
            ),
            patch.object(agrocare, "ensure_app_schema"),
            patch.object(
                agrocare, "embed_texts",
                return_value=[[0.1] * agrocare.KNOWLEDGE_EMBEDDING_DIMENSIONS],
            ) as embed,
        ):
            response = client.post("/admin/documents", data={
                "document": (BytesIO(b"Source passage one.\\n\\nSource passage two."), "source.txt"),
                "source_title": "Authorized source title",
                "authors": "Named author",
                "publisher": "Public agency",
                "publication_year": "2021",
                "source_url": "https://example.org/source",
                "language_code": "en",
            })

        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.get_json()["is_verified"])
        self.assertGreaterEqual(response.get_json()["chunks"], 1)
        self.assertEqual(embed.call_args.kwargs["task_type"], "RETRIEVAL_DOCUMENT")
        self.assertTrue(second_connection.committed)
        insert_query, insert_params = second_connection.fake_cursor.statements[0]
        self.assertIn("verified_agro_documents", insert_query)
        self.assertNotIn(True, insert_params)
        self.assertIn("verified_agro_document_chunks", second_connection.fake_cursor.statements[1][0])

    def test_duplicate_document_hash_is_rejected_before_embedding(self):
        class ExistingDocumentCursor(DocumentIngestionCursor):
            def fetchone(self):
                return {"id": 17}

        connection = DocumentIngestionConnection()
        connection.fake_cursor = ExistingDocumentCursor()
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
        with (
            patch.object(agrocare, "get_db_connection", return_value=connection),
            patch.object(agrocare, "ensure_app_schema"),
            patch.object(agrocare, "embed_texts") as embed,
        ):
            response = client.post("/admin/documents", data={
                "document": (BytesIO(b"same document text"), "same.txt"),
                "source_title": "Source title",
            })

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["document_id"], 17)
        embed.assert_not_called()

    def test_pdf_text_extraction_preserves_page_numbers(self):
        with patch.object(
            agrocare, "PdfReader",
            return_value=type("Reader", (), {
                "is_encrypted": False,
                "pages": [
                    type("Page", (), {"extract_text": lambda self: "Page one source text."})(),
                    type("Page", (), {"extract_text": lambda self: "Page two source text."})(),
                ],
            })(),
        ):
            chunks = agrocare.extract_document_pages("source.pdf", b"%PDF-1.7")

        self.assertEqual([item["page_number"] for item in chunks], [1, 2])
        self.assertIn("Page one source text.", chunks[0]["content"])
        self.assertIn("Page two source text.", chunks[1]["content"])

    def test_invalid_document_types_and_scanned_pdf_are_rejected(self):
        with self.assertRaises(agrocare.KnowledgeDocumentError) as unsupported:
            agrocare.extract_document_pages("source.docx", b"text")
        self.assertEqual(unsupported.exception.status_code, 415)

        with patch.object(
            agrocare, "PdfReader",
            return_value=type("Reader", (), {
                "is_encrypted": False,
                "pages": [type("Page", (), {"extract_text": lambda self: ""})()],
            })(),
        ):
            with self.assertRaises(agrocare.KnowledgeDocumentError) as no_text:
                agrocare.extract_document_pages("scan.pdf", b"%PDF-1.7")
        self.assertEqual(no_text.exception.status_code, 422)

    def test_chat_rejects_invalid_language_and_invalid_image(self):
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["user_id"] = 42

        response = client.post("/chat", json={
            "message": "Question",
            "language": "fr",
        })
        self.assertEqual(response.status_code, 400)

        response = client.post(
            "/chat",
            data={
                "message": "Plant",
                "language": "en-IN",
                "image": (BytesIO(b"not an image"), "plant.png", "image/png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)

    def test_translation_retrieves_evidence_in_requested_language(self):
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["user_id"] = 42
        with patch.object(
            agrocare, "retrieve_verified_knowledge", return_value=[]
        ):
            response = client.post("/translate", data={
                "question": "Rice disease symptoms",
                "language": "te-IN",
            })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["language"], "te")
        self.assertEqual(
            response.get_json()["answer"],
            agrocare.ABSTENTION_BY_LANGUAGE["te"],
        )

    def test_translation_can_generate_source_cited_kannada_answer(self):
        model = FakeModel("ಪರಿಶೀಲಿತ ಮಾಹಿತಿ [S1].")
        agrocare.gemini_client = type("Client", (), {"models": model})()
        agrocare.GEMINI_AVAILABLE = True
        evidence = [{
            "crop_name": "Rice",
            "topic": "Disease symptoms",
            "content": "A verified passage.",
            "source_title": "Verified source",
            "authors": None,
            "publisher": "Public university",
            "publication_year": 2020,
            "page_number": 4,
            "source_url": None,
            "language_code": "en",
        }]
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["user_id"] = 42
        with patch.object(
            agrocare, "retrieve_verified_knowledge", return_value=evidence
        ):
            response = client.post("/translate", data={
                "question": "Rice symptoms",
                "language": "kn-IN",
            })

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["language"], "kn")
        self.assertEqual(result["confidence"], "sufficient_evidence")
        self.assertEqual(result["evidence"][0]["page"], 4)
        self.assertIn("Kannada", model.contents[0])

    def test_admin_page_includes_knowledge_management(self):
        client = agrocare.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
            browser_session["admin_username"] = "reviewer"

        response = client.get("/admin")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Verified Knowledge Base", response.data)
        self.assertIn(b"Add unverified record", response.data)

    def test_admin_can_delete_knowledge_record(self):
        client = agrocare.app.test_client()
        connection = AdminKnowledgeConnection()
        with client.session_transaction() as browser_session:
            browser_session["is_admin"] = True
        with (
            patch.object(agrocare, "get_db_connection", return_value=connection),
            patch.object(agrocare, "ensure_app_schema"),
        ):
            response = client.delete("/admin/knowledge/23")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "DELETE FROM verified_agro_knowledge",
            connection.fake_cursor.statements[0][0],
        )
        self.assertTrue(connection.committed)


if __name__ == "__main__":
    unittest.main()
