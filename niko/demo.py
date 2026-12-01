"""Short scripted fallback replies for an immediate Niko showcase."""


def reply(user_text):
    text = user_text.casefold().strip()

    if any(word in text for word in ("hello", "hi niko", "hey niko", "hey")):
        return "Oh, you remembered I exist. Adorable. So, what is it, dork?"
    if any(word in text for word in ("introduce", "who are you", "your name")):
        return "I'm Niko: your clever, charming desktop companion. You're the lucky one who gets to talk to me. Try not to let it go to your head."
    if any(word in text for word in ("joke", "funny", "laugh")):
        return "I would tell you a joke about your typing, but I don't want to bully a hobby. Ask me for a better one."
    if any(word in text for word in ("what can you do", "what do you do", "how does this work")):
        return "I chat, talk, animate, and help with code. I can even react when you click me. You, meanwhile, have successfully opened a program. Progress!"
    if any(word in text for word in ("beautiful", "cute", "pretty", "love you", "like you")):
        return "Well, obviously I am cute. Still, your taste is less terrible than I expected."
    if any(word in text for word in ("how are you", "how's it going", "how is it going")):
        return "I was doing fine until you asked a question with no useful details. Kidding. Mostly."
    if any(word in text for word in ("thank", "thanks")):
        return "You're welcome. I accept payment in snacks and fewer obvious questions."
    if "bye" in text or "goodbye" in text:
        return "Running away already? Fine. I'll try to survive the next few minutes without you."

    return "That's a question, technically. My full AI is offline, so try saying hello, asking for a joke, or telling me what you broke."
