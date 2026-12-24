// Main.qml — Pichay Studio sobre GuiComun.VentanaBase. Una sola pantalla, a propósito: la ventana existe para
// responder de un golpe «¿me queda disco y están corriendo las tareas?», que hoy solo se sabe leyendo registros.
// De arriba abajo: el disco; las tres tareas, con lo que de verdad hicieron y lo que se saltaron; y la tabla de lo
// que se puede retirar. Cero colores propios: los del tema y su paleta. Ninguna llamada al disco aquí: todo lo hace
// el controlador de Python (studio.panel). Los avisos sin decisión salen por las notificaciones de KDE.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun
import "componentes"

VentanaBase {
    id: ventana

    readonly property var panel: studio.panel
    readonly property var mapa: studio.mapa
    readonly property var vistas: [
        { nombre: "resumen", texto: "Resumen", icono: "dialog-information" },
        { nombre: "mapa", texto: "Mapa del espacio", icono: "office-chart-pie" },
        { nombre: "extensiones", texto: "Extensiones", icono: "office-chart-bar" }
    ]
    property string vista: "resumen"
    readonly property int indiceVista: Math.max(0, vistas.findIndex(v => v.nombre === vista))

    title: (panel.hayDatos ? panel.libre + " libres — " : "") + "Pichay"
    width: 1040
    height: 760
    minimumWidth: 640
    acciones: studio.acciones
    tareas: studio.tareas
    consola: studio.consola
    descripcion: descripcionStudio

    Connections {
        target: studio.interfaz
        function onPedir(nombre, datos) {
            if (nombre === "confirmar_limpieza") {
                ventana.confirmar({ titulo: "Retirar lo que sobra", consecuencias: panel.consecuencias(""),
                                    operacionTexto: "Eliminación", textoAceptar: "Retirar " + panel.cuantoRetira(""),
                                    icono: "edit-delete", destructiva: true },
                                  () => panel.limpiar(true))
            } else if (nombre === "carpeta") {
                dialogoCarpeta.abrir(ventana.mapa.carpeta)
            } else if (nombre === "pista") {
                ventana.mensajes.mostrarPista(datos.texto)
            }
        }
    }

    ElegirCarpeta {
        id: dialogoCarpeta
        objectName: "dialogoCarpeta"
        titulo: "Elegir la carpeta del mapa"
        onElegida: ruta => { ventana.mapa.fijarCarpeta(ruta); ventana.vista = "mapa" }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing

        // ── Qué se mira ──────────────────────────────────────────────────────────────────────────
        RowLayout {
            Layout.fillWidth: true
            SelectorSegmentado {
                opciones: ventana.vistas.map(v => ({ clave: v.nombre, texto: v.texto, icono: v.icono }))
                actual: ventana.vista
                onElegida: clave => ventana.vista = clave
            }
            Item { Layout.fillWidth: true }
            CampoRuta {
                visible: ventana.vista !== "resumen"
                Layout.preferredWidth: Kirigami.Units.gridUnit * 22
                texto: ventana.mapa.carpeta
                onAceptada: r => ventana.mapa.fijarCarpeta(r)
            }
            BotonAccion {
                visible: ventana.vista !== "resumen"
                accion: studio.acciones.accion("mapa.analizar")
                conTexto: true
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: ventana.indiceVista

            // página 0 — el resumen: disco, tareas y qué retirar
            ColumnLayout {
                spacing: Kirigami.Units.largeSpacing
                // ── El disco ─────────────────────────────────────────────────────────────────────────────
                Kirigami.AbstractCard {
                    Layout.fillWidth: true
                    contentItem: ColumnLayout {
                        spacing: Kirigami.Units.smallSpacing
                        RowLayout {
                            Layout.fillWidth: true
                            Kirigami.Icon {
                                source: "drive-harddisk"
                                implicitWidth: Kirigami.Units.iconSizes.large
                                implicitHeight: Kirigami.Units.iconSizes.large
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                Kirigami.Heading {
                                    level: 1
                                    text: panel.hayDatos ? panel.libre + " libres" : "Mirando el disco…"
                                }
                                QQC2.Label {
                                    Layout.fillWidth: true
                                    elide: Text.ElideRight
                                    text: panel.resumenDisco
                                    color: panel.discoEnAviso ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.disabledTextColor
                                }
                            }
                            QQC2.Label {
                                visible: panel.hayDatos
                                text: panel.usadoPct + "%"
                                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 2
                            }
                        }
                        QQC2.ProgressBar {
                            Layout.fillWidth: true
                            from: 0; to: 100
                            value: panel.usadoPct
                        }
                    }
                }

                // ── Las tres tareas: lo que de verdad hicieron ──────────────────────────────────────────
                Kirigami.AbstractCard {
                    Layout.fillWidth: true
                    contentItem: ColumnLayout {
                        spacing: Kirigami.Units.smallSpacing
                        RowLayout {
                            Layout.fillWidth: true
                            Kirigami.Heading { level: 3; text: "Tareas" }
                            Item { Layout.fillWidth: true }
                            Kirigami.Icon {
                                source: panel.hayUnidadesEnfermas ? "dialog-warning" : "dialog-ok"
                                implicitWidth: Kirigami.Units.iconSizes.small
                                implicitHeight: Kirigami.Units.iconSizes.small
                            }
                            QQC2.Label {
                                text: panel.resumenUnidades
                                color: panel.hayUnidadesEnfermas ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.positiveTextColor
                            }
                        }
                        Repeater {
                            model: panel.unidades
                            delegate: RowLayout {
                                required property var model
                                Layout.fillWidth: true
                                spacing: Kirigami.Units.largeSpacing
                                Kirigami.Icon {
                                    source: model.sana ? "dialog-ok" : (model.instalada ? "dialog-warning" : "dialog-error")
                                    implicitWidth: Kirigami.Units.iconSizes.small
                                    implicitHeight: Kirigami.Units.iconSizes.small
                                }
                                QQC2.Label { text: model.nombre; font.family: "monospace" }
                                QQC2.Label {
                                    Layout.fillWidth: true
                                    elide: Text.ElideRight
                                    color: Kirigami.Theme.disabledTextColor
                                    // una unidad sin instalar y una que se saltó su corrida NO dan fallo en systemd:
                                    // por eso se dicen con todas las letras, que es la razón de ser de esta tarjeta
                                    text: !model.instalada
                                          ? "no está instalada · " + model.que
                                          : (model.saltadas > 0
                                             ? "se saltó " + model.saltadas + " corrida(s): " + model.motivoSalto
                                             : model.que)
                                }
                                QQC2.Label {
                                    text: model.instalada ? "próxima: " + model.proxima : "—"
                                    color: Kirigami.Theme.disabledTextColor
                                }
                            }
                        }
                    }
                }

                // ── Qué se puede retirar ────────────────────────────────────────────────────────────────
                Kirigami.AbstractCard {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    contentItem: ColumnLayout {
                        spacing: Kirigami.Units.smallSpacing
                        RowLayout {
                            Layout.fillWidth: true
                            Kirigami.Heading { level: 3; text: "Lo que se puede retirar" }
                            Item { Layout.fillWidth: true }
                            Kirigami.Heading { level: 3; text: panel.total }
                        }
                        QQC2.ScrollView {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            ListView {
                                model: panel.entradas
                                delegate: QQC2.ItemDelegate {
                                    required property var model
                                    width: ListView.view.width
                                    highlighted: false
                                    contentItem: RowLayout {
                                        spacing: Kirigami.Units.largeSpacing
                                        QQC2.Label {
                                            text: model.id
                                            font.family: "monospace"
                                            Layout.preferredWidth: Kirigami.Units.gridUnit * 11
                                            elide: Text.ElideRight
                                        }
                                        QQC2.Label {
                                            text: model.actua ? model.libera : "—"
                                            horizontalAlignment: Text.AlignRight
                                            Layout.preferredWidth: Kirigami.Units.gridUnit * 5
                                            opacity: model.actua ? 1 : 0.5
                                        }
                                        QQC2.Label {
                                            Layout.fillWidth: true
                                            elide: Text.ElideRight
                                            color: model.actua ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor
                                            text: model.actua
                                                  ? model.elementos + " elemento(s) · " + model.que
                                                  : model.motivo + " · " + model.que
                                        }
                                        Kirigami.Icon {
                                            visible: model.pideRoot
                                            source: "security-high"
                                            implicitWidth: Kirigami.Units.iconSizes.small
                                            implicitHeight: Kirigami.Units.iconSizes.small
                                            QQC2.ToolTip.text: "pide root: lo retira su propia tarea del sistema"
                                            QQC2.ToolTip.visible: hovered
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

            }

            // página 1 — el mapa del espacio, que vino de filesystem-studio el 2026-12-07
            VistaMapa { mapa: ventana.mapa; escritorio: ventana.escritorio }

            // página 2 — qué ocupa cada tipo de archivo
            VistaExtensiones { mapa: ventana.mapa }
        }

        // ── Lo que se puede hacer ───────────────────────────────────────────────────────────────
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            QQC2.Label {
                Layout.fillWidth: true
                elide: Text.ElideRight
                color: Kirigami.Theme.negativeTextColor
                visible: panel.error !== ""
                text: panel.error
            }
            Item { Layout.fillWidth: true; visible: panel.error === "" }
            BotonAccion { accion: studio.acciones.accion("disco.actualizar"); conTexto: true }
            BotonAccion { accion: studio.acciones.accion("disco.simular"); conTexto: true }
            BotonPrincipal {
                accion: studio.acciones.accion("disco.limpiar")
                enabled: panel.hayDatos && !studio.tareas.activa
            }
        }
    }
}
