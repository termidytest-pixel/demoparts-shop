"""The page "Help me choose" (R-19), and the staff page with its switch (R-26)."""
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView, View

from demoparts.assistant import conversation as conversations
from demoparts.assistant import limits
from demoparts.assistant.builds import get_lower_prices


class AssistantView(TemplateView):
    template_name = 'oscar/assistant/assistant_page.html'

    def get(self, request, *args, **kwargs):
        number = conversations.get_number(request.session)
        conversation = conversations.load(number)
        is_available = limits.is_open() and not conversation.is_not_available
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
                conversations.load(number), limits.is_open(), message, is_too_long=True)
        if message:
            conversations.add_message(number, message)
        return redirect(f"{reverse('assistant')}#latest")

    def show(self, conversation, is_available, text, is_too_long=False):
        with_build = [turn for turn in conversation.turns if turn.build]
        prices = get_lower_prices([turn.build for turn in with_build])
        for turn, price in zip(with_build, prices):
            turn.full_set_price = price
        return self.render_to_response(self.get_context_data(
            turns=conversation.turns, is_full=conversation.is_full,
            is_available=is_available, text=text, is_too_long=is_too_long))


class StartAgainView(View):
    def post(self, request):
        conversations.start_again(request.session)
        return redirect('assistant')


class SwitchView(TemplateView):
    """For staff only: urls.py checks it."""
    template_name = 'oscar/dashboard/assistant/switch.html'

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            is_on=limits.is_on(), use=limits.get_use(),
            daily_limit=limits.DAILY_LIMIT, **kwargs)

    def post(self, request):
        # The button says what it does, so a second click changes nothing.
        choice = request.POST.get('switch')
        if choice in ('on', 'off'):
            limits.turn(choice == 'on')
            messages.success(request, f'The assistant is {choice}.')
        return redirect('assistant-switch')
