package br.visionflow.app.ui

import android.content.Intent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CameraAlt
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.List
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import br.visionflow.app.data.ListKind
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VisionFlowApp(vm: AppViewModel = viewModel()) {
    var tab by remember { mutableIntStateOf(0) }
    val watchAlert by vm.watchAlert.collectAsState()
    val message by vm.message.collectAsState()
    val lastVote by vm.lastVote.collectAsState()
    val history by vm.history.collectAsState()
    val queue by vm.queue.collectAsState()

    MaterialTheme {
        Scaffold(
            topBar = { TopAppBar(title = { Text("VisionFlow") }) },
            bottomBar = {
                NavigationBar {
                    NavigationBarItem(
                        selected = tab == 0, onClick = { tab = 0 },
                        icon = { Icon(Icons.Filled.CameraAlt, contentDescription = null) },
                        label = { Text("Câmera") },
                    )
                    NavigationBarItem(
                        selected = tab == 1, onClick = { tab = 1 },
                        icon = { Icon(Icons.Filled.History, contentDescription = null) },
                        label = { Text("Histórico") },
                    )
                    NavigationBarItem(
                        selected = tab == 2, onClick = { tab = 2 },
                        icon = { Icon(Icons.Filled.List, contentDescription = null) },
                        label = { Text("Listas") },
                    )
                    NavigationBarItem(
                        selected = tab == 3, onClick = { tab = 3 },
                        icon = { Icon(Icons.Filled.Settings, contentDescription = null) },
                        label = { Text("Ajustes") },
                    )
                }
            },
        ) { padding ->
            Column(Modifier.padding(padding).fillMaxSize()) {
                watchAlert?.let { plate ->
                    Text(
                        "⚠️ ATENÇÃO: placa $plate está na sua lista de atenção.",
                        color = Color.White,
                        modifier = Modifier.fillMaxWidth()
                            .background(Color(0xFFB3261E)).padding(12.dp),
                    )
                }
                message?.let {
                    Text(it, Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp))
                }
                when (tab) {
                    0 -> CameraScreen(lastVote, history, queue.count { it.status == "PENDING" }, watchAlert, vm::onReadings, vm::runDemo)
                    1 -> HistoryScreen(vm)
                    2 -> ListsScreen(vm)
                    else -> SettingsScreen(vm)
                }
            }
        }
    }

    watchAlert?.let { plate ->
        AlertDialog(
            onDismissRequest = { vm.watchAlert.value = null },
            title = { Text("Placa em atenção") },
            text = { Text("A placa confirmada $plate está na sua lista de atenção.") },
            confirmButton = {
                TextButton(onClick = { vm.watchAlert.value = null }) { Text("Entendi") }
            },
        )
    }
}

@Composable
private fun HistoryScreen(vm: AppViewModel) {
    val history by vm.history.collectAsState()
    val context = LocalContext.current
    var lookupPlate by remember { mutableStateOf<String?>(null) }

    fun share(text: String, subject: String) {
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "text/plain"
            putExtra(Intent.EXTRA_SUBJECT, subject)
            putExtra(Intent.EXTRA_TEXT, text)
        }
        context.startActivity(Intent.createChooser(intent, subject))
    }

    Column(Modifier.fillMaxSize().padding(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { share(vm.exportCsv(), "VisionFlow histórico CSV") }) {
                Text("Exportar CSV")
            }
            OutlinedButton(onClick = { share(vm.exportJson(), "VisionFlow histórico JSON") }) {
                Text("Exportar JSON")
            }
            OutlinedButton(onClick = { vm.clearHistory() }) { Text("Apagar tudo") }
        }
        if (history.isEmpty()) {
            Text("Nenhuma placa confirmada ainda.", Modifier.padding(top = 16.dp))
        }
        LazyColumn(Modifier.padding(top = 8.dp)) {
            items(history) { entry ->
                Card(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                    Column(Modifier.padding(12.dp)) {
                        Text(entry.plate, style = MaterialTheme.typography.titleLarge)
                        val whenText = SimpleDateFormat("dd/MM/yyyy HH:mm:ss", Locale("pt", "BR"))
                            .format(Date(entry.confirmedAtMillis))
                        Text(
                            "${entry.format} · ${entry.votes} votos · confiança " +
                                "%.2f".format(entry.meanConfidence) +
                                " · $whenText · fonte: ${entry.source}"
                        )
                        TextButton(onClick = { lookupPlate = entry.plate }) {
                            Text("Consultar provedor (BYOK)")
                        }
                    }
                }
            }
        }
    }

    lookupPlate?.let { plate ->
        val cost = vm.settings.estimatedCostCents
        AlertDialog(
            onDismissRequest = { lookupPlate = null },
            title = { Text("Confirmar consulta") },
            text = {
                Text(
                    "Consultar $plate no provedor configurado por você. " +
                        "Custo estimado: R$ ${"%.2f".format(cost / 100.0)} " +
                        "(valor configurável em Ajustes). " +
                        "Usadas hoje: ${vm.settings.lookupsUsedToday()}" +
                        "/${vm.settings.dailyLookupCap}."
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    vm.enqueueLookup(plate)
                    lookupPlate = null
                }) { Text("Consultar") }
            },
            dismissButton = {
                TextButton(onClick = { lookupPlate = null }) { Text("Cancelar") }
            },
        )
    }
}

@Composable
private fun ListsScreen(vm: AppViewModel) {
    val lists by vm.plateLists.collectAsState()
    var plate by remember { mutableStateOf("") }
    var note by remember { mutableStateOf("") }
    var kind by remember { mutableStateOf(ListKind.WATCH) }

    Column(Modifier.fillMaxSize().padding(12.dp)) {
        OutlinedTextField(
            value = plate, onValueChange = { plate = it.uppercase() },
            label = { Text("Placa (ABC1D23)") }, modifier = Modifier.fillMaxWidth(),
        )
        OutlinedTextField(
            value = note, onValueChange = { note = it },
            label = { Text("Observação (opcional)") }, modifier = Modifier.fillMaxWidth(),
        )
        Row(
            Modifier.padding(vertical = 8.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            FilterChip(
                selected = kind == ListKind.ALLOWED,
                onClick = { kind = ListKind.ALLOWED },
                label = { Text("Permitidos") },
            )
            FilterChip(
                selected = kind == ListKind.WATCH,
                onClick = { kind = ListKind.WATCH },
                label = { Text("Atenção") },
            )
            Button(onClick = {
                vm.addToList(plate, kind, note)
                plate = ""; note = ""
            }) { Text("Adicionar") }
        }
        LazyColumn {
            items(lists) { entry ->
                Card(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                    Row(
                        Modifier.fillMaxWidth().padding(12.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Column {
                            Text(entry.plate, style = MaterialTheme.typography.titleMedium)
                            Text(
                                (if (entry.kind == ListKind.WATCH.name) "Atenção" else "Permitidos") +
                                    if (entry.note.isNotBlank()) " · ${entry.note}" else ""
                            )
                        }
                        TextButton(onClick = { vm.removeFromList(entry.plate) }) {
                            Text("Remover")
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SettingsScreen(vm: AppViewModel) {
    val queue by vm.queue.collectAsState()
    var baseUrl by remember { mutableStateOf(vm.settings.providerBaseUrl) }
    var apiKey by remember { mutableStateOf(vm.settings.providerApiKey) }
    var cap by remember { mutableStateOf(vm.settings.dailyLookupCap.toString()) }
    var cost by remember { mutableStateOf(vm.settings.estimatedCostCents.toString()) }

    LazyColumn(Modifier.fillMaxSize().padding(12.dp)) {
        item {
            Text("Provedor de consulta (BYOK)", style = MaterialTheme.typography.titleMedium)
            Text(
                "Cole a sua chave de API: o app reconhece o provedor pelo formato " +
                    "(Gemini AQ./AIza, OpenAI sk-, Claude sk-ant-, OpenRouter sk-or-, " +
                    "Groq gsk_), configura URL, modelo e autenticação sozinho, salva " +
                    "no cofre do aparelho e já testa a conexão. Sem chave embutida, " +
                    "sem scraping."
            )
            var pastedKey by remember { mutableStateOf("") }
            var recognized by remember {
                mutableStateOf(
                    br.visionflow.app.provider.ProviderDetect
                        .byId(vm.settings.providerId)
                        .takeIf { vm.settings.providerApiKey.isNotBlank() }
                )
            }
            OutlinedTextField(
                value = pastedKey,
                onValueChange = { value ->
                    pastedKey = value
                    val profile = vm.autoConfigureFromKey(value)
                    if (profile != null) {
                        recognized = profile
                        baseUrl = profile.baseUrl
                        apiKey = value.trim()
                    }
                },
                label = { Text("Cole sua chave de API") },
                visualTransformation = PasswordVisualTransformation(),
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
            )
            recognized?.let { profile ->
                Text(
                    "✓ ${profile.displayName} · modelo ${vm.settings.providerModel} · " +
                        "chave guardada no cofre",
                    Modifier.padding(top = 4.dp),
                )
            }
            OutlinedTextField(
                value = baseUrl, onValueChange = { baseUrl = it },
                label = { Text("URL base do provedor") },
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
            )
            OutlinedTextField(
                value = apiKey, onValueChange = { apiKey = it },
                label = { Text("Chave de API (sua)") },
                visualTransformation = PasswordVisualTransformation(),
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = cap, onValueChange = { cap = it.filter(Char::isDigit) },
                    label = { Text("Teto consultas/dia") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    modifier = Modifier.weight(1f).padding(top = 8.dp),
                )
                OutlinedTextField(
                    value = cost, onValueChange = { cost = it.filter(Char::isDigit) },
                    label = { Text("Custo estimado (centavos)") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    modifier = Modifier.weight(1f).padding(top = 8.dp),
                )
            }
            Row(
                Modifier.padding(top = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Button(onClick = {
                    vm.settings.providerBaseUrl = baseUrl
                    vm.settings.providerApiKey = apiKey
                    vm.settings.dailyLookupCap = cap.toIntOrNull() ?: 0
                    vm.settings.estimatedCostCents = cost.toIntOrNull() ?: 0
                    vm.message.value = "Ajustes salvos no cofre do aparelho."
                }) { Text("Salvar") }
                OutlinedButton(onClick = {
                    vm.settings.providerBaseUrl = baseUrl
                    vm.settings.providerApiKey = apiKey
                    vm.testConnection()
                }) { Text("Testar conexão") }
            }
            Text(
                "Consultas usadas hoje: ${vm.settings.lookupsUsedToday()}" +
                    "/${vm.settings.dailyLookupCap}",
                Modifier.padding(top = 8.dp),
            )
            Text(
                "Fila offline de consultas",
                style = MaterialTheme.typography.titleMedium,
                modifier = Modifier.padding(top = 20.dp),
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { vm.processQueueNow() }) { Text("Processar agora") }
                OutlinedButton(onClick = { vm.clearFinishedQueue() }) { Text("Limpar concluídas") }
            }
            if (queue.isEmpty()) Text("Fila vazia.")
        }
        items(queue) { entry ->
            Card(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                Column(Modifier.padding(12.dp)) {
                    Text("${entry.plate} · ${entry.state}")
                    entry.resultSummary?.let { Text(it) }
                }
            }
        }
    }
}
