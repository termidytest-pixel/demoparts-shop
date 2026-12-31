"""Saving a build, and the page "Saved builds" in the account (R-30, R-33)."""
from urllib.parse import urlencode

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import redirect_to_login
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import TemplateView, View
from oscar.core.loading import get_class

from demoparts.build.parts import (
    PLACES, build_address, get_open_kind, get_parts, get_total)
from demoparts.compat import PROCESSOR
from demoparts.discount.full_set import get_full_set_price
from demoparts.saved_builds.models import NAME_LENGTH, SavedBuild, get_name_key

PageTitleMixin = get_class('customer.mixins', 'PageTitleMixin')

# In the address of the build page: the name that the customer already has.
# partials/saved_builds.html then asks if they want to replace that build.
TAKEN_PARAMETER = 'taken'

# In the address of the list: the number of the build whose name can be changed.
RENAME_PARAMETER = 'rename'


class NameForm(forms.Form):
    name = forms.CharField(max_length=NAME_LENGTH, error_messages={
        'required': 'Please write a name for this build.',
        'max_length': f'The name can have up to {NAME_LENGTH} characters.'})


def save_build(owner, name, chosen, replace):
    """Save {kind: part}; return False if the name is taken and stays as it was."""
    try:
        with transaction.atomic():
            build = None
            if replace:
                build = owner.saved_builds.filter(name_key=get_name_key(name)).first()
            if build:
                build.name = name
                build.save()
                build.parts.all().delete()
            else:
                build = owner.saved_builds.create(name=name)
            for kind, part in chosen.items():
                build.parts.create(kind=kind, sku=part.sku, name=part.name)
    except IntegrityError:
        return False
    return True


class SaveBuildView(View):
    http_method_names = ['post']

    def post(self, request):
        skus = {kind: request.POST[kind] for kind in PLACES if request.POST.get(kind)}
        address = build_address(get_open_kind(request.POST), skus)
        if not request.user.is_authenticated:  # signed out in another tab
            return redirect_to_login(address, reverse('customer:login'))

        form = NameForm(request.POST)
        if not form.is_valid():
            for error in form.errors['name']:
                messages.error(request, error)
            return redirect(address)

        parts = get_parts(request.strategy)
        chosen = {
            kind: parts[kind][sku] for kind, sku in skus.items() if sku in parts[kind]}
        if not chosen:
            return redirect(address)
        name = form.cleaned_data['name']
        if not save_build(request.user, name, chosen, 'replace' in request.POST):
            return redirect(f'{address}&{urlencode({TAKEN_PARAMETER: name})}#save-build')
        messages.success(request, f'Your build is saved as {name}.')
        return redirect(address)


class SavedBuildsView(LoginRequiredMixin, PageTitleMixin, TemplateView):
    template_name = 'oscar/saved_builds/list.html'
    page_title = 'Saved builds'
    active_tab = 'saved-builds'

    def get_context_data(self, **kwargs):
        renamed = self.request.GET.get(RENAME_PARAMETER)
        parts = get_parts(self.request.strategy)
        builds = []
        for build in self.request.user.saved_builds.prefetch_related('parts'):
            # The parts that we still sell.
            chosen = {
                saved.kind: parts[saved.kind][saved.sku] for saved in build.parts.all()
                if saved.sku in parts[saved.kind]}
            builds.append({
                'build': build,
                'total': get_total(part.price for part in chosen.values()),
                'full_set_price': get_full_set_price(chosen),
                'is_open': str(build.pk) == renamed,
            })
        return super().get_context_data(builds=builds, **kwargs)


class OpenSavedBuildView(LoginRequiredMixin, View):
    """Leads to the build page with the parts that we still sell."""

    def get(self, request, pk):
        build = get_object_or_404(SavedBuild, pk=pk, owner=request.user)
        saved_parts = {saved.kind: saved for saved in build.parts.all()}
        parts = get_parts(request.strategy)
        skus = {}
        for kind in PLACES:
            if kind not in saved_parts:
                continue
            saved = saved_parts[kind]
            part = parts[kind].get(saved.sku)
            if part is None:
                messages.warning(request, f'We no longer sell {saved.name}.')
                continue
            skus[kind] = part.sku
            if part.is_sold_out:
                messages.warning(request, f'{part.name} is sold out.')
        return redirect(build_address(PROCESSOR, skus))


class RenameSavedBuildView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        build = get_object_or_404(SavedBuild, pk=pk, owner=request.user)
        address = reverse('saved_builds:list')
        field_address = f'{address}?{urlencode({RENAME_PARAMETER: pk})}'
        form = NameForm(request.POST)
        if not form.is_valid():
            for error in form.errors['name']:
                messages.error(request, error)
            return redirect(field_address)

        build.name = form.cleaned_data['name']
        try:
            with transaction.atomic():
                build.save()
        except IntegrityError:
            messages.error(request, 'You already have a build with this name.')
            return redirect(field_address)
        return redirect(address)


class DeleteSavedBuildView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        get_object_or_404(SavedBuild, pk=pk, owner=request.user).delete()
        return redirect('saved_builds:list')
