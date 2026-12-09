from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import TestCase
from rest_framework.test import APIClient
from langchain_core.documents import Document

from ..models import ImageTask
from geom_challenges.services.chatbot_service import DirectGroqChain


class ChatbotAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @patch("geom_challenges.views.get_chat_chain")
    def test_chat_uses_the_active_session_figure_when_not_in_request(self, mock_get_chat_chain):
        challenge = ImageTask.objects.create(correct_answer="cuadrado", status="completed")
        session = self.client.session
        session["current_challenge_id"] = str(challenge.pk)
        session.save()
        chain = Mock()
        chain.run.return_value = "Observa el patrón de puntos."
        mock_get_chat_chain.return_value = chain

        response = self.client.post(
            "/api/chat/",
            {"mensaje": "¿Cómo descubro la figura?"},
            format="json",
        )

        self.assertEqual(response.status_code, 200, msg=response.content.decode())
        self.assertEqual(response.json()["respuesta"], "Observa el patrón de puntos.")
        chain.run.assert_called_once_with(
            {"user_input": "¿Cómo descubro la figura?", "current_shape": "cuadrado"}
        )

    @patch("geom_challenges.views.get_chat_chain")
    def test_chat_endpoint_returns_a_meaningful_response_for_how_to_play(self, mock_get_chat_chain):
        class DummyChain:
            def run(self, payload):
                return "Claro, para jugar debes observar la figura oculta y adivinar cuál es."

        mock_get_chat_chain.return_value = DummyChain()

        response = self.client.post(
            "/api/chat/",
            {"mensaje": "como juego?", "figura_actual": "cuadrado"},
            format="json",
        )

        self.assertEqual(response.status_code, 200, msg=response.content.decode())

        data = response.json()
        self.assertNotIn("detail", data)
        self.assertIn("respuesta", data)

        response_text = data["respuesta"]
        self.assertTrue(response_text.strip(), "La respuesta del chatbot está vacía")
        self.assertNotIn("error", response_text.lower())
        self.assertNotIn("traceback", response_text.lower())
        self.assertEqual(data["puntos_a_sumar_o_restar"], 0)

    @patch("geom_challenges.views.get_chat_chain")
    def test_chat_endpoint_subtracts_a_point_for_an_incorrect_guess(self, mock_get_chat_chain):
        class DummyChain:
            def run(self, payload):
                return "No es esa figura. [RESPUESTA_INCORRECTA]"

        mock_get_chat_chain.return_value = DummyChain()

        response = self.client.post(
            "/api/chat/",
            {"mensaje": "¿Es un círculo?", "figura_actual": "cuadrado"},
            format="json",
        )

        self.assertEqual(response.status_code, 200, msg=response.content.decode())
        self.assertEqual(response.json()["puntos_a_sumar_o_restar"], -1)
        self.assertNotIn("[RESPUESTA_INCORRECTA]", response.json()["respuesta"])


class ChatbotRetrievalTests(TestCase):
    def test_chatbot_includes_retrieved_pdf_chunks_in_groq_prompt(self):
        vector_store = Mock()
        vector_store.similarity_search.return_value = [
            Document(
                page_content="El jugador debe observar el patrón de puntos para descubrir la silueta.",
                metadata={"source": "guia.pdf", "page": 2},
            )
        ]
        groq_client = Mock()
        groq_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="Observa el patrón de puntos.")
                )
            ]
        )
        groq_module = SimpleNamespace(Groq=Mock(return_value=groq_client))

        with patch.dict("sys.modules", {"groq": groq_module}), patch.dict(
            "os.environ",
            {"GROQ_API_KEY": "test-key", "GROQ_MODEL": "openai/gpt-oss-20b"},
        ):
            response = DirectGroqChain(vector_store).invoke(
                {"user_input": "¿Cómo descubro la figura?", "current_shape": "cuadrado"}
            )

        vector_store.similarity_search.assert_called_once_with("¿Cómo descubro la figura?", k=4)
        groq_client.chat.completions.create.assert_called_once()
        self.assertEqual(
            groq_client.chat.completions.create.call_args.kwargs["model"],
            "openai/gpt-oss-20b",
        )
        user_prompt = groq_client.chat.completions.create.call_args.kwargs["messages"][1]["content"]
        self.assertIn("El jugador debe observar el patrón de puntos", user_prompt)
        self.assertIn("guia.pdf, página 3", user_prompt)
        self.assertEqual(response, "Observa el patrón de puntos.")
