from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RegistrationForm, RegistrationStatusForm
from .models import Registration, Workshop


def workshop_catalog(request):
    query = request.GET.get("q", "").strip()
    workshops = Workshop.objects.all()
    if query:
        workshops = workshops.filter(
            Q(title__icontains=query) | Q(code__icontains=query)
        )

    paginator = Paginator(workshops, 3)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "workshops/catalog.html",
        {
            "page_obj": page_obj,
            "query": query,
        },
    )


def workshop_detail(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    return render(
        request,
        "workshops/detail.html",
        {
            "workshop": workshop,
        },
    )


def register(request):
    closed_notice = None

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            registration = form.save(commit=False)
            registration.status = Registration.Status.PENDING
            registration.save()
            return redirect(
                "workshops:register_success",
                registration_id=registration.registration_id,
            )
    else:
        initial = {}
        workshop_param = request.GET.get("workshop", "").strip()
        if workshop_param:
            selected = None
            if workshop_param.isdigit():
                selected = Workshop.objects.filter(pk=int(workshop_param)).first()
            if selected is None:
                closed_notice = "The selected workshop was not found. Please pick an open workshop."
            elif not selected.registration_open:
                closed_notice = (
                    f"Registration for '{selected.title}' ({selected.code}) is currently closed."
                )
            else:
                initial["workshop"] = selected
        form = RegistrationForm(initial=initial)

    return render(
        request,
        "workshops/register.html",
        {
            "form": form,
            "closed_notice": closed_notice,
        },
    )


def register_success(request, registration_id):
    registration = get_object_or_404(
        Registration.objects.select_related("workshop"),
        registration_id=registration_id.upper(),
    )
    return render(
        request,
        "workshops/register_success.html",
        {
            "registration": registration,
        },
    )


def registration_status(request):
    registration = None
    not_found_id = None

    if request.method == "POST":
        form = RegistrationStatusForm(request.POST)
        if form.is_valid():
            ref_id = form.cleaned_data["registration_id"]
            registration = (
                Registration.objects.select_related("workshop")
                .filter(registration_id=ref_id)
                .first()
            )
            if registration is None:
                not_found_id = ref_id
    else:
        form = RegistrationStatusForm()

    return render(
        request,
        "workshops/status.html",
        {
            "form": form,
            "registration": registration,
            "not_found_id": not_found_id,
        },
    )
