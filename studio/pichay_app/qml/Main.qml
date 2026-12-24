// Main.qml — Pichay Studio sobre GuiComun.VentanaBase. Un tablero de vigilancia: se abre en el resumen, que contesta
// de un vistazo «¿cuánto queda, qué sobra y corren las tareas?». Tres vistas (Ctrl+1 a Ctrl+3): el resumen, el mapa
// del espacio y las extensiones. Arriba, a la izquierda, qué se mira; a la derecha, las órdenes de ESA vista (antes
// las del disco seguían abajo, desactivadas, mientras se miraba el mapa). Al pie, la barra de estado: cuándo se leyó
// lo que se ve, la tarea en curso con su progreso y el estado final de la última orden. Lo que escribió una
// simulación o una limpieza está en el panel de salida (F4), que se abre solo al simular.
// Cero colores propios: los del tema. Ninguna llamada al disco aquí: todo lo hacen los controladores de Python
// (studio.panel, studio.mapa). Los avisos sin decisión salen por las notificaciones de KDE.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import QtCore
import org.kde.kirigami as Kirigami
import GuiComun
import GuiComun.Diseno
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
    readonly property bool enResumen: vista === "resumen"
    property bool salidaAbierta: false
    // con poco ancho los botones de la barra se quedan en su icono (con su nombre accesible y su ayuda)
    readonly property bool estrecha: width < Kirigami.Units.gridUnit * 52

    title: (panel.hayDatos ? panel.libre + " libres — " : "") + "Pichay"
    width: 1040
    height: 760
    minimumWidth: 640
    minimumHeight: 480
    acciones: studio.acciones
    tareas: studio.tareas
    consola: studio.consola
    descripcion: descripcionStudio

    // la vista activa se recuerda (R33) y Python la conoce: de ella depende qué hace F5 y qué órdenes proceden
    Settings { category: "pichay"; property alias vista: ventana.vista }
    onVistaChanged: studio.interfaz.fijarVista(vista)
    Component.onCompleted: { studio.interfaz.fijarVista(vista); if (enResumen) resumen.enfocarLista() }
    onSalidaAbiertaChanged: studio.acciones.marcar("ver.salida", salidaAbierta)

    Connections {
        target: studio.interfaz
        function onPedir(nombre, datos) {
            switch (nombre) {
            case "carpeta": dialogoCarpeta.abrir(ventana.mapa.carpeta); break
            case "pista": ventana.mensajes.mostrarPista(datos.texto); break
            case "vista": ventana.vista = datos.nombre; break
            case "salida": panelSalida.mostrarSalida(); ventana.salidaAbierta = true; break
            case "dolphin": vistaMapa.mostrarEnDolphin(); break
            }
        }
    }
    Connections {
        target: studio.acciones
        function onDisparada(nombre, marcada) {
            if (nombre === "ver.salida") ventana.salidaAbierta = marcada
            // Pichay se configura en config.sh (umbrales, ENTRADAS, calendario): «Configurar Pichay…» lo abre
            else if (nombre === "app.ajustes") ventana.escritorio.abrirConAplicacion(ventana.panel.rutaConfig)
        }
    }

    ElegirCarpeta {
        id: dialogoCarpeta
        objectName: "dialogoCarpeta"
        titulo: "Elegir la carpeta del mapa"
        onElegida: ruta => { ventana.mapa.fijarCarpeta(ruta); ventana.vista = "mapa" }
    }

    footer: BarraEstado {
        objectName: "barraEstado"
        tareas: studio.tareas
        resumen: ventana.enResumen ? ventana.panel.resumenBarra : ventana.mapa.carpetaVisible + " · " + ventana.mapa.resumen
        onProgresoPulsado: ventana.salidaAbierta = true
    }

    QQC2.SplitView {
        anchors.fill: parent
        orientation: Qt.Vertical

        ColumnLayout {
            QQC2.SplitView.fillHeight: true
            QQC2.SplitView.minimumHeight: Kirigami.Units.gridUnit * 12
            spacing: 0

            // ── qué se mira · qué se puede hacer con ello ───────────────────────────────────────────────────────
            RowLayout {
                Layout.fillWidth: true
                Layout.margins: Diseno.separacion
                spacing: Diseno.ajustado
                SelectorSegmentado {
                    objectName: "selectorVista"
                    titulo: "Vista"
                    opciones: ventana.vistas.map((v, i) => ({ clave: v.nombre, texto: v.texto, icono: v.icono,
                                                              descripcion: v.texto + " (Ctrl+" + (i + 1) + ")" }))
                    actual: ventana.vista
                    onElegida: clave => ventana.vista = clave
                }
                Item { Layout.fillWidth: true }

                // el resumen: mirar, ensayar y —separado de lo demás— retirar
                BotonAccion {
                    visible: ventana.enResumen
                    accion: studio.acciones.accion("disco.actualizar")
                    conTexto: !ventana.estrecha
                }
                BotonAccion {
                    objectName: "botonSimular"
                    visible: ventana.enResumen
                    accion: studio.acciones.accion("disco.simular")
                    conTexto: !ventana.estrecha
                }
                QQC2.ToolSeparator { visible: ventana.enResumen; Layout.leftMargin: Diseno.separacion; Layout.rightMargin: Diseno.separacion }
                BotonPrincipal {
                    objectName: "botonRetirar"
                    visible: ventana.enResumen
                    accion: studio.acciones.accion("disco.limpiar")
                }

                // el mapa y las extensiones: qué carpeta y analizarla
                CampoRuta {
                    visible: !ventana.enResumen
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 22
                    Layout.fillWidth: true
                    Layout.maximumWidth: Kirigami.Units.gridUnit * 26
                    titulo: "Elegir la carpeta del mapa"
                    nombreAccesible: "Carpeta que mide el mapa"
                    texto: ventana.mapa.carpetaVisible
                    carpetaInicial: ventana.mapa.carpeta
                    onAceptada: r => ventana.mapa.fijarCarpeta(r)
                }
                BotonAccion {
                    visible: !ventana.enResumen
                    accion: studio.acciones.accion("disco.actualizar")
                    conTexto: false
                }
                BotonAccion {
                    objectName: "botonAnalizar"
                    visible: !ventana.enResumen
                    accion: studio.acciones.accion("mapa.analizar")
                    conTexto: !ventana.estrecha
                }
            }
            Kirigami.Separator { Layout.fillWidth: true }

            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: ventana.indiceVista

                // página 0 — el resumen: de un vistazo
                VistaResumen { id: resumen; panel: ventana.panel; acciones: studio.acciones }

                // página 1 — el mapa del espacio, que vino de filesystem-studio el 2026-12-07
                VistaMapa { id: vistaMapa; mapa: ventana.mapa; escritorio: ventana.escritorio }

                // página 2 — qué ocupa cada tipo de archivo
                VistaExtensiones { mapa: ventana.mapa }
            }
        }

        // lo que escribió la última simulación o limpieza, y el registro de la sesión
        PanelInferior {
            id: panelSalida
            objectName: "panelSalida"
            visible: ventana.salidaAbierta
            QQC2.SplitView.preferredHeight: altoPreferido
            QQC2.SplitView.minimumHeight: altoMinimo
            consola: studio.consola
            onCerrar: ventana.salidaAbierta = false
        }
    }
}
