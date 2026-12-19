import secrets

from django.db import IntegrityError, models, transaction


def generate_registration_id():
    return f"REG-{secrets.token_hex(4).upper()}"


class Workshop(models.Model):
    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    duration = models.CharField(max_length=100)
    venue = models.CharField(max_length=200)
    scheduled_date = models.DateField()
    registration_open = models.BooleanField(default=True)

    class Meta:
        ordering = ["scheduled_date", "code"]

    def __str__(self):
        return f"{self.code} - {self.title}"


class Registration(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        CONFIRMED = "Confirmed", "Confirmed"
        CANCELLED = "Cancelled", "Cancelled"

    registration_id = models.CharField(max_length=12, unique=True, editable=False)
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    workshop = models.ForeignKey(
        Workshop,
        on_delete=models.PROTECT,
        related_name="registrations",
    )
    message = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.registration_id} ({self.full_name})"

    def _assign_unique_id(self):
        candidate = generate_registration_id()
        while Registration.objects.filter(registration_id=candidate).exists():
            candidate = generate_registration_id()
        self.registration_id = candidate

    def save(self, *args, **kwargs):
        if self.registration_id:
            return super().save(*args, **kwargs)

        for _ in range(5):
            self._assign_unique_id()
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                self.registration_id = ""
        raise IntegrityError("Could not generate a unique registration ID.")
