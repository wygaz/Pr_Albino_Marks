from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('sermoes', '0003_sermao_views')]
    operations = [migrations.AddField(model_name='sermao', name='relatorio_tecnico_html',
                                     field=models.TextField(blank=True, default=''))]
