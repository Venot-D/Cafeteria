from django.db import models
from django.utils import timezone
from decimal import Decimal

class Insumo(models.Model):
    """Insumos básicos (materia prima)"""
    UNIDAD_CHOICES = [
        ('g', 'Gramos'),
        ('ml', 'Mililitros'),
        ('kg', 'Kilogramos'),
        ('l', 'Litros'),
    ]
    
    nombre = models.CharField(max_length=50, unique=True)
    unidad_medida = models.CharField(max_length=2, choices=UNIDAD_CHOICES)
    costo_unitario = models.DecimalField(max_digits=15, decimal_places=4, help_text="Costo por unidad (gramo/ml)")
    stock_actual = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0'))
    stock_minimo = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0'), help_text="Stock mínimo para alertas")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'insumos'
        verbose_name = 'Insumo'
        verbose_name_plural = 'Insumos'
        
    def __str__(self):
        return f"{self.nombre} ({self.stock_actual}{self.unidad_medida})"
    
    def actualizar_stock(self, cantidad):
        """Actualiza stock con validación"""
        nuevo_stock = self.stock_actual + cantidad
        if nuevo_stock < 0:
            raise ValueError(f"Stock insuficiente de {self.nombre}")
        self.stock_actual = nuevo_stock
        self.save()
        return self.stock_actual

class Producto(models.Model):
    """Productos que se venden (bebidas)"""
    nombre = models.CharField(max_length=50, unique=True)
    descripcion = models.TextField(blank=True)
    precio_venta = models.DecimalField(max_digits=15, decimal_places=2)
    activo = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'productos'
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        
    def __str__(self):
        return f"{self.nombre} - ${self.precio_venta}"
    
    @property
    def costo_total(self):
        """Calcula el costo total del producto basado en su receta"""
        total = Decimal('0')
        for detalle in self.receta_detalles.all():
            total += detalle.cantidad * detalle.insumo.costo_unitario
        return total
    
    @property
    def margen_ganancia(self):
        """Calcula el margen de ganancia"""
        return self.precio_venta - self.costo_total
    
    @property
    def margen_porcentaje(self):
        """Calcula el margen como porcentaje"""
        if self.precio_venta > 0:
            return (self.margen_ganancia / self.precio_venta) * 100
        return 0

class RecetaDetalle(models.Model):
    """Detalle de receta (qué insumos y cuánto lleva cada producto)"""
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='receta_detalles')
    insumo = models.ForeignKey(Insumo, on_delete=models.CASCADE, related_name='receta_detalles')
    cantidad = models.DecimalField(max_digits=15, decimal_places=2, help_text="Cantidad del insumo necesaria")
    
    class Meta:
        db_table = 'receta_detalles'
        verbose_name = 'Detalle de Receta'
        verbose_name_plural = 'Detalles de Recetas'
        unique_together = ['producto', 'insumo']
        
    def __str__(self):
        return f"{self.producto.nombre} - {self.insumo.nombre}: {self.cantidad}{self.insumo.unidad_medida}"

class Venta(models.Model):
    """Registro de ventas realizadas"""
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='ventas')
    cantidad = models.IntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=15, decimal_places=2)
    costo_unitario = models.DecimalField(max_digits=15, decimal_places=2)
    margen_unitario = models.DecimalField(max_digits=15, decimal_places=2)
    
    fecha_venta = models.DateTimeField(default=timezone.now)
    usuario = models.CharField(max_length=100, blank=True, help_text="Usuario que realizó la venta")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'ventas'
        verbose_name = 'Venta'
        verbose_name_plural = 'Ventas'
        ordering = ['-fecha_venta']
        
    def __str__(self):
        return f"{self.producto.nombre} x{self.cantidad} - ${self.precio_unitario} ({self.fecha_venta.date()})"
    
    @property
    def total_ingreso(self):
        return self.precio_unitario * self.cantidad
    
    @property
    def total_costo(self):
        return self.costo_unitario * self.cantidad
    
    @property
    def total_margen(self):
        return self.margen_unitario * self.cantidad
    
    def save(self, *args, **kwargs):
        """Override para calcular automáticamente los costos"""
        if not self.costo_unitario:
            self.costo_unitario = self.producto.costo_total
        if not self.margen_unitario:
            self.margen_unitario = self.precio_unitario - self.costo_unitario
        super().save(*args, **kwargs)

class MovimientoInventario(models.Model):
    """Historial de movimientos de inventario"""
    TIPO_MOVIMIENTO = [
        ('ENTRADA', 'Carga de Proveedor'),
        ('SALIDA', 'Consumo por Venta'),
        ('AJUSTE', 'Ajuste Manual'),
        ('PERDIDA', 'Pérdida/Merma'),
    ]
    
    insumo = models.ForeignKey(Insumo, on_delete=models.CASCADE, related_name='movimientos')
    tipo = models.CharField(max_length=20, choices=TIPO_MOVIMIENTO)
    cantidad = models.DecimalField(max_digits=15, decimal_places=2, help_text="Positivo para entradas, negativo para salidas")
    stock_antes = models.DecimalField(max_digits=15, decimal_places=2)
    stock_despues = models.DecimalField(max_digits=15, decimal_places=2)
    
    venta_relacionada = models.ForeignKey(Venta, on_delete=models.SET_NULL, null=True, blank=True)
    descripcion = models.CharField(max_length=200, blank=True)
    usuario = models.CharField(max_length=100, blank=True)
    
    fecha_movimiento = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'movimientos_inventario'
        verbose_name = 'Movimiento de Inventario'
        verbose_name_plural = 'Movimientos de Inventario'
        ordering = ['-fecha_movimiento']
        
    def __str__(self):
        return f"{self.tipo} - {self.insumo.nombre}: {self.cantidad} ({self.fecha_movimiento.strftime('%Y-%m-%d %H:%M')})"

class AuditoriaEvento(models.Model):
    """Registro completo de auditoría (reemplaza al historial del código original)"""
    TIPO_EVENTO = [
        ('CARGA', 'Carga de Proveedor'),
        ('VENTA', 'Venta Realizada'),
        ('AJUSTE', 'Ajuste de Inventario'),
        ('LOGIN', 'Inicio de Sesión'),
        ('LOGOUT', 'Cierre de Sesión'),
    ]
    
    tipo = models.CharField(max_length=20, choices=TIPO_EVENTO)
    descripcion = models.TextField()
    
    # Datos resumen
    venta = models.ForeignKey(Venta, on_delete=models.SET_NULL, null=True, blank=True)
    ingreso_total = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0'))
    costo_total = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0'))
    margen_total = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0'))
    
    # Snapshot de inventario después del evento
    snapshot_inventario = models.JSONField(default=dict, help_text="Estado del inventario después del evento")
    
    usuario = models.CharField(max_length=100, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    fecha_evento = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'auditoria_eventos'
        verbose_name = 'Evento de Auditoría'
        verbose_name_plural = 'Eventos de Auditoría'
        ordering = ['-fecha_evento']
        
    def __str__(self):
        return f"{self.tipo} - {self.fecha_evento.strftime('%Y-%m-%d %H:%M')}"

class ConfiguracionSistema(models.Model):
    """Configuración global del sistema"""
    clave = models.CharField(max_length=100, unique=True)
    valor = models.TextField()
    descripcion = models.CharField(max_length=200, blank=True)
    tipo_dato = models.CharField(max_length=20, choices=[
        ('STRING', 'Texto'),
        ('INTEGER', 'Entero'),
        ('DECIMAL', 'Decimal'),
        ('BOOLEAN', 'Booleano'),
        ('JSON', 'JSON'),
    ], default='STRING')
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'configuracion_sistema'
        verbose_name = 'Configuración'
        verbose_name_plural = 'Configuraciones'
        
    def __str__(self):
        return f"{self.clave} = {self.valor[:50]}"