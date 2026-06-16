"""
     Strip the channel - specific mesagge befor enter the pipelines 
"""

import re

class ChannelNormalizer:

    def normalize(self, raw: str, channel: str) -> str:
        sources = {
            "email": self._normalize_email,
            "whatsapp": self._normalize_whatsapp,
            "ticket": self._normalize_ticket,
            "chat": self._normalize_chat,
        }

        source = sources.get(channel, self._normalize_chat)
        return source(raw).strip()


    @staticmethod
    def _normalize_email(text: str)-> str:
        lines = text.splitlines()
        body_lines = []
        in_header = True
        for line in lines:
            if in_header and re.match(r"^(From|To|Subject|Date|Cc):", line):
                continue
            in_header = False

            if line.startswith(">"):
                continue
            body_lines.append(line)
        
        return "\n".join(body_lines).strip()
    
    @staticmethod
    def _normalize_whatsapp(text: str)-> str:

        text = re.sub(r"^[\U00010000-\U0010ffff\u2600-\u27BF]+\s*", "", text)

        text = re.sub(r"\n{3,}", "\n\n", text)
        return text
    
    @staticmethod
    def  _normalize_ticket(text: str) -> str:
        text = re.sub(r"^(Issue|Description|Summary|Priority):\s*", "", text, flags=re.MULTILINE)
        return text

    @staticmethod
    def _normalize_chat(text: str) -> str:
        return text.strip()