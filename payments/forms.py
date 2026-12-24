from django import forms

MAX_TAMANO_VOUCHER = 5 * 1024 * 1024  # 5 MB


class VoucherForm(forms.Form):
    """Subida de la captura de pantalla del pago Yape."""

    voucher = forms.ImageField(
        label='Captura del pago en Yape',
        help_text='Pantallazo donde se vea el importe y la operación (máx. 5 MB).',
    )

    def clean_voucher(self):
        archivo = self.cleaned_data['voucher']
        if archivo.size > MAX_TAMANO_VOUCHER:
            raise forms.ValidationError('La imagen pesa más de 5 MB.')
        return archivo
