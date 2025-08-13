from services.deepseek_service import DeepSeekService

class AIService:
    def __init__(self):
        self.deepseek = DeepSeekService()

    def query(self, prompt):
        return self.deepseek.query(prompt)
    