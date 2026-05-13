import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "codex.settings")
django.setup()

from cafeteria.models import Insumo, Producto, RecetaDetalle

def seed():
    # Insumos
    cafe, _ = Insumo.objects.get_or_create(nombre='cafe', defaults={'unidad_medida': 'g', 'costo_unitario': 0.05, 'stock_actual': 0})
    agua, _ = Insumo.objects.get_or_create(nombre='agua', defaults={'unidad_medida': 'ml', 'costo_unitario': 0.001, 'stock_actual': 0})
    leche, _ = Insumo.objects.get_or_create(nombre='leche', defaults={'unidad_medida': 'ml', 'costo_unitario': 0.008, 'stock_actual': 0})
    azucar, _ = Insumo.objects.get_or_create(nombre='azucar', defaults={'unidad_medida': 'g', 'costo_unitario': 0.01, 'stock_actual': 0})

    # Productos
    espresso, _ = Producto.objects.get_or_create(nombre='espresso', defaults={'precio_venta': 2.50})
    RecetaDetalle.objects.get_or_create(producto=espresso, insumo=cafe, defaults={'cantidad': 20})
    RecetaDetalle.objects.get_or_create(producto=espresso, insumo=agua, defaults={'cantidad': 50})

    americano, _ = Producto.objects.get_or_create(nombre='americano', defaults={'precio_venta': 3.00})
    RecetaDetalle.objects.get_or_create(producto=americano, insumo=cafe, defaults={'cantidad': 20})
    RecetaDetalle.objects.get_or_create(producto=americano, insumo=agua, defaults={'cantidad': 150})
    RecetaDetalle.objects.get_or_create(producto=americano, insumo=azucar, defaults={'cantidad': 5})

    latte, _ = Producto.objects.get_or_create(nombre='latte', defaults={'precio_venta': 4.50})
    RecetaDetalle.objects.get_or_create(producto=latte, insumo=cafe, defaults={'cantidad': 20})
    RecetaDetalle.objects.get_or_create(producto=latte, insumo=agua, defaults={'cantidad': 50})
    RecetaDetalle.objects.get_or_create(producto=latte, insumo=leche, defaults={'cantidad': 150})
    RecetaDetalle.objects.get_or_create(producto=latte, insumo=azucar, defaults={'cantidad': 10})

    capuccino, _ = Producto.objects.get_or_create(nombre='capuccino', defaults={'precio_venta': 4.00})
    RecetaDetalle.objects.get_or_create(producto=capuccino, insumo=cafe, defaults={'cantidad': 20})
    RecetaDetalle.objects.get_or_create(producto=capuccino, insumo=agua, defaults={'cantidad': 50})
    RecetaDetalle.objects.get_or_create(producto=capuccino, insumo=leche, defaults={'cantidad': 100})
    RecetaDetalle.objects.get_or_create(producto=capuccino, insumo=azucar, defaults={'cantidad': 5})

    print("Data seeded successfully")

if __name__ == "__main__":
    seed()
