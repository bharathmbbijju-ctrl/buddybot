replies = {
    "hello": "Hi! How can I help you?",
    "name": "I am your first chatbot.",
    "college": "Tell me about your college!",
}

print("Bot: Hello! Type 'bye' to exit.")

while True:
    message = input("You: ").lower()

    if message == "bye":
        print("Bot: Goodbye!")
        break

    for word, reply in replies.items():
        if word in message:
            print("Bot:", reply)
            break
    else:
        print("Bot: Sorry, I don't understand yet.")