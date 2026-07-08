from decimal import Decimal
from django import forms


class LoginForm(forms.Form):
    email = forms.EmailField(
        label='E-mail',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'seu@email.com', 'autofocus': True}),
    )
    password = forms.CharField(
        label='Senha',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '••••••••'}),
    )


class RegisterForm(forms.Form):
    full_name = forms.CharField(
        max_length=150, label='Nome completo',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'João Silva'}),
    )
    email = forms.EmailField(
        label='E-mail',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'seu@email.com'}),
    )
    document = forms.CharField(
        max_length=18, label='CPF/CNPJ', required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '000.000.000-00'}),
    )
    phone = forms.CharField(
        max_length=20, label='Telefone', required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '(11) 9 9999-9999'}),
    )
    password = forms.CharField(
        min_length=8, label='Senha',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    password_confirm = forms.CharField(
        label='Confirmar senha',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )

    def clean(self):
        data = super().clean()
        if data.get('password') and data.get('password_confirm'):
            if data['password'] != data['password_confirm']:
                raise forms.ValidationError('As senhas não coincidem.')
        return data


class DepositForm(forms.Form):
    amount = forms.DecimalField(
        label='Valor (R$)',
        min_value=Decimal('10.00'),
        max_value=Decimal('50000.00'),
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': '0,00',
            'step': '0.01',
        }),
    )


class FreightQuoteForm(forms.Form):
    origin_zip = forms.CharField(
        max_length=9, label='CEP de Origem',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '00000-000'}),
    )
    destination_zip = forms.CharField(
        max_length=9, label='CEP de Destino',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '00000-000'}),
    )
    weight_kg = forms.DecimalField(
        label='Peso (kg)', min_value=Decimal('0.05'), decimal_places=3,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.300', 'step': '0.001'}),
    )
    length_cm = forms.DecimalField(
        label='Comprimento (cm)', min_value=Decimal('1'), decimal_places=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '20', 'step': '0.1'}),
    )
    width_cm = forms.DecimalField(
        label='Largura (cm)', min_value=Decimal('1'), decimal_places=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '15', 'step': '0.1'}),
    )
    height_cm = forms.DecimalField(
        label='Altura (cm)', min_value=Decimal('1'), decimal_places=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '10', 'step': '0.1'}),
    )

    def clean_origin_zip(self):
        return self.cleaned_data['origin_zip'].replace('-', '').replace(' ', '')

    def clean_destination_zip(self):
        return self.cleaned_data['destination_zip'].replace('-', '').replace(' ', '')


class ShipmentTrackForm(forms.Form):
    tracking_code = forms.CharField(
        max_length=30, label='Código de Rastreio',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'AA000000000BR',
            'style': 'text-transform: uppercase;',
        }),
    )

    def clean_tracking_code(self):
        return self.cleaned_data['tracking_code'].strip().upper()
