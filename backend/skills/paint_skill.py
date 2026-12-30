from typing import Any, Dict, List
from .base_skill import BaseSkill


class PaintSkill(BaseSkill):

    @property
    def name(self) -> str:
        return "paint"

    @property
    def triggers(self) -> List[str]:
        return ["paint", "painting", "draw", "drawing", "drawing board", "canvas",
                "disegna", "disegno", "dipingi", "dipingere", "lavagna"]

    def handle(self, command: str, lang: str = "en") -> Dict[str, Any]:
        it = lang == "it"
        return {
            "action": "paint_open",
            "message": "Ecco la sua lavagna, signore." if it else "Here is your drawing board.",
        }