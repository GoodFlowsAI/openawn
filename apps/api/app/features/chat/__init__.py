"""Chat: visitor messages and answers.

Receive a message, check rate limits, call the rag pipeline, stream the reply with
source links and save the conversation. When the engine is not sure, hand over to
leads.
Screens: the widget, the test chat, Conversations.
"""
