from services.ai_service import AIService

def test_query():
    ai = AIService()
    assert ai.query("Olá") == "Resposta AI"
