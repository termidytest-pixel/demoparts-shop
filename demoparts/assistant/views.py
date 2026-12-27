"""The page "Help me choose" (R-19): a short conversation with the assistant."""
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView, View

from demoparts.assistant import conversation as conversations
from demoparts.assistant import model


class AssistantView(TemplateView):
    template_name = 'oscar/assistant/assistant_page.html'

    def get(self, request, *args, **kwargs):
        number = conversations.get_number(request.session)
        conversation = conversations.load(number)
        is_available = model.has_key() and not conversation.is_not_available
        if conversation.is_not_available:
            # Opening the page again is how the customer tries again.
            conversation.is_not_available = False
            conversations.store.set(number, conversation)
        return self.show(conversation, is_available, conversation.draft)

    def post(self, request, *args, **kwargs):
        number = conversations.get_number(request.session)
        # A browser sends two characters for each new line.
        message = request.POST.get('message', '').replace('\r\n', '\n').strip()
        if len(message) > conversations.MAX_CHARACTERS:
            return self.show(
                conversations.load(number), model.has_key(), message, is_too_long=True)
        if message:
            conversations.add_message(number, message)
        return redirect(f"{reverse('assistant')}#latest")

    def show(self, conversation, is_available, text, is_too_long=False):
        return self.render_to_response(self.get_context_data(
            turns=conversation.turns, is_full=conversation.is_full,
            is_available=is_available, text=text, is_too_long=is_too_long))


class StartAgainView(View):
    def post(self, request):
        conversations.start_again(request.session)
        return redirect('assistant')
