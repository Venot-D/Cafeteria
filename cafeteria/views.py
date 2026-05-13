from django.shortcuts import render, get_object_or_404
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from decimal import Decimal
from .models import *

@csrf_exempt
@transaction.atomic
def preparar_bebida(request, producto_nombre):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        producto = get_object_or_404(Producto, nombre__iexact=producto_nombre, activo=True)
        
        # Verificar stock suficiente
        stock_suficiente = True
        for detalle in producto.receta_detalles.select_related('insumo'):
            if detalle.insumo.stock_actual < detalle.cantidad:
                stock_suficiente = False
                break
        
        if not stock_suficiente:
            return JsonResponse({'error': 'Materia prima insuficiente'}, status=400)
        
        # Registrar movimientos de inventario
        movimientos = []
        for detalle in producto.receta_detalles.select_related('insumo'):
            insumo = detalle.insumo
            stock_antes = insumo.stock_actual
            
            insumo.stock_actual -= detalle.cantidad
            insumo.save()
            
            movimientos.append(MovimientoInventario(
                insumo=insumo,
                tipo='SALIDA',
                cantidad=-detalle.cantidad,
                stock_antes=stock_antes,
                stock_despues=insumo.stock_actual,
                descripcion=f"Consumo para {producto.nombre}",
                usuario="admin"
            ))
        
        MovimientoInventario.objects.bulk_create(movimientos)
        
        # Crear registro de venta
        costo_unitario = producto.costo_total
        venta = Venta.objects.create(
            producto=producto,
            cantidad=1,
            precio_unitario=producto.precio_venta,
            costo_unitario=costo_unitario,
            margen_unitario=producto.margen_ganancia,
            usuario="admin"
        )
        
        # Registrar en auditoría
        AuditoriaEvento.objects.create(
            tipo='VENTA',
            descripcion=f"Venta de {producto.nombre}",
            venta=venta,
            ingreso_total=venta.precio_unitario,
            costo_total=costo_unitario,
            margen_total=venta.margen_unitario,
            snapshot_inventario={
                insumo.nombre: float(insumo.stock_actual) 
                for insumo in Insumo.objects.all()
            },
            usuario="admin"
        )
        
        return JsonResponse({
            'success': True,
            'producto': producto.nombre,
            'precio': float(producto.precio_venta),
            'margen': float(producto.margen_ganancia)
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@transaction.atomic
def cargar_inventario(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
        
    try:
        data = json.loads(request.body)
        movimientos = []
        
        for insumo_nombre in ['cafe', 'agua', 'leche', 'azucar']:
            cantidad_val = int(data.get(insumo_nombre, 0))
            if cantidad_val > 0:
                try:
                    insumo = Insumo.objects.get(nombre=insumo_nombre)
                except Insumo.DoesNotExist:
                    return JsonResponse({'error': f'Insumo "{insumo_nombre}" no existe en la base de datos. Ejecuta seed.py para inicializar.'}, status=400)
                
                stock_antes = insumo.stock_actual
                
                cantidad_dec = Decimal(str(cantidad_val))
                insumo.stock_actual += cantidad_dec
                insumo.save()
                
                movimientos.append(MovimientoInventario(
                    insumo=insumo,
                    tipo='ENTRADA',
                    cantidad=cantidad_dec,
                    stock_antes=stock_antes,
                    stock_despues=insumo.stock_actual,
                    descripcion="Carga de proveedor",
                    usuario="admin"
                ))
        
        if movimientos:
            MovimientoInventario.objects.bulk_create(movimientos)
            
            AuditoriaEvento.objects.create(
                tipo='CARGA',
                descripcion=f"Carga de inventario",
                snapshot_inventario={
                    insumo.nombre: float(insumo.stock_actual) 
                    for insumo in Insumo.objects.all()
                },
                usuario="admin"
            )
        
        return JsonResponse({'success': True, 'movimientos': len(movimientos)})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def obtener_estadisticas(request):
    ventas_totales = Venta.objects.count()
    utilidad_total = Venta.objects.aggregate(total=models.Sum('margen_unitario'))['total'] or Decimal('0')
    
    # Obtener inventario actual
    inventario = {insumo.nombre: float(insumo.stock_actual) for insumo in Insumo.objects.all()}
    
    return JsonResponse({
        'ventas_totales': ventas_totales,
        'utilidad_total': float(utilidad_total),
        'inventario': inventario
    })

def obtener_historial(request):
    eventos = AuditoriaEvento.objects.all().order_by('fecha_evento')
    historial = []
    
    prev_snapshot = {'cafe': 0, 'agua': 0, 'leche': 0, 'azucar': 0}
    
    for evento in eventos:
        curr_snapshot = evento.snapshot_inventario
        
        # Calcular deltas
        c = curr_snapshot.get('cafe', 0) - prev_snapshot.get('cafe', 0)
        a = curr_snapshot.get('agua', 0) - prev_snapshot.get('agua', 0)
        l = curr_snapshot.get('leche', 0) - prev_snapshot.get('leche', 0)
        z = curr_snapshot.get('azucar', 0) - prev_snapshot.get('azucar', 0)
        
        actividad = evento.descripcion
        if evento.tipo == 'VENTA' and evento.venta:
            actividad = f"VENTA: {evento.venta.producto.nombre.upper()}"
        elif evento.tipo == 'CARGA':
            actividad = "CARGA PROVEEDOR"
            
        historial.append({
            "FECHA": evento.fecha_evento.strftime("%Y-%m-%d %H:%M:%S"),
            "ACTIVIDAD": actividad,
            "Δ CAFÉ": c,
            "Δ AGUA": a,
            "Δ LECHE": l,
            "Δ AZÚCAR": z,
            "INGRESO ($)": float(evento.ingreso_total),
            "COSTO PROD ($)": float(evento.costo_total),
            "MARGEN ($)": float(evento.margen_total)
        })
        
        prev_snapshot = curr_snapshot
        
    return JsonResponse({'historial': historial})