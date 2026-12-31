# 37 tachar en Android y Windows (nativo)

En PWA, Capacitor, Tauri o Electron sirve la biblioteca tal cual. En nativo:

Compose:
```kotlin
@Composable
fun PrecioTachado(antes: String, ahora: String, oferta: Color = MaterialTheme.colorScheme.error) {
    val raya = remember(antes, ahora) { Animatable(0f) }
    val paso = remember(antes, ahora) { Animatable(0f) }
    LaunchedEffect(antes, ahora) {
        delay(350); raya.animateTo(1f, tween(320)); paso.animateTo(1f, tween(300))
    }
    Row(Modifier.clearAndSetSemantics { contentDescription = "Antes $antes, ahora $ahora" }, verticalAlignment = Alignment.Bottom, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(antes, maxLines = 1, softWrap = false, fontSize = lerp(30.sp, 18.sp, paso.value),
            color = LocalContentColor.current.copy(alpha = 1f - .28f * paso.value),
            modifier = Modifier.drawWithContent { drawContent(); drawLine(oferta, Offset(0f, size.height * .54f), Offset(size.width * raya.value, size.height * .54f), 2.dp.toPx()) })
        Text(ahora, maxLines = 1, softWrap = false, fontSize = 30.sp, fontWeight = FontWeight.Bold, color = oferta,
            modifier = Modifier.graphicsLayer { alpha = paso.value; translationY = (1f - paso.value) * 12.dp.toPx() })
    }
}
```
Con la escala de animación del sistema en 0, Compose salta al final solo.

WinUI 3:
```xml
<StackPanel Orientation="Horizontal" Spacing="8" AutomationProperties.Name="Antes S/ 45.00, ahora S/ 36.00">
  <Grid VerticalAlignment="Bottom">
    <TextBlock Text="S/ 45.00" FontSize="18" Opacity=".72"/>
    <Rectangle Height="2" Fill="{ThemeResource SystemFillColorCriticalBrush}" VerticalAlignment="Center">
      <Rectangle.RenderTransform><ScaleTransform x:Name="Raya" ScaleX="1"/></Rectangle.RenderTransform>
    </Rectangle>
  </Grid>
  <TextBlock x:Name="Nuevo" Text="S/ 36.00" FontSize="30" FontWeight="Bold" Foreground="{ThemeResource SystemFillColorCriticalBrush}"/>
</StackPanel>
```
Anima `Raya.ScaleX` de 0 a 1 (320 ms, a los 350 ms) y `Nuevo.Opacity` de 0 a 1 (320 ms, a los 670 ms) con un `Storyboard`, solo si `new UISettings().AnimationsEnabled`. Sin animación ya se ve el resultado final.
