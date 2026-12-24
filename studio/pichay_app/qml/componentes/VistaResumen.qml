// VistaResumen — el tablero de vigilancia: se lee de un vistazo. Arriba, lo que se viene a mirar —cuánto disco se
// usa (un anillo, el único de la vista) y tres cifras: lo libre frente al umbral, lo que se puede retirar hoy y
// cuántas tareas corren—. Debajo, las tres tareas con su estado en palabras (una sin instalar y una que se saltó su
// corrida no dan fallo en systemd: aquí se dicen), y la lista de lo que hoy se puede retirar, de mayor a menor, con
// su barra. Lo que hoy no actúa queda plegado, con su motivo, a un clic.
//
// Una entrada se elige (clic, o flechas con la lista enfocada): se abre su descripción entera y sus dos órdenes,
// «Simular solo esta» (Intro) y «Retirar solo esta…» (Supr). Nada se calcula aquí: todo lo redacta `studio.panel`.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import QtCore
import org.kde.kirigami as Kirigami
import GuiComun
import GuiComun.Diseno

Item {
    id: raiz

    property var panel
    property var acciones
    property bool inactivasAbiertas: false           // lo que hoy no actúa, plegado por omisión
    Settings { category: "resumen"; property alias inactivasAbiertas: raiz.inactivasAbiertas }

    function enfocarLista() { lista.forceActiveFocus() }

    // ── el motor no respondió: qué pasó, a qué afecta y qué hacer (no una línea roja suelta) ──────────────────────
    ColumnLayout {
        visible: raiz.panel.error !== ""
        anchors.centerIn: parent
        width: Math.min(parent.width - Diseno.margenPagina * 2, Diseno.anchoLectura)
        spacing: Diseno.holgado
        TarjetaError {
            objectName: "tarjetaError"
            Layout.fillWidth: true
            error: raiz.panel.errorPresentable
        }
        BotonAccion {
            Layout.alignment: Qt.AlignRight
            accion: raiz.acciones.accion("disco.actualizar")
            plano: false
        }
    }

    Kirigami.PlaceholderMessage {
        visible: raiz.panel.error === "" && !raiz.panel.hayDatos
        anchors.centerIn: parent
        width: parent.width - Diseno.seccion * 2
        icon.name: "drive-harddisk"
        text: "Mirando el disco…"
    }

    ColumnLayout {
        visible: raiz.panel.hayDatos
        anchors.fill: parent
        spacing: Diseno.separacion

        // ── de un vistazo ───────────────────────────────────────────────────────────────────────────────────────
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: false                  // un Layout dentro de otro se estira por omisión
            Layout.leftMargin: Diseno.margenPagina
            Layout.rightMargin: Diseno.margenPagina
            Layout.topMargin: Diseno.separacion
            spacing: Diseno.holgado
            AnilloProgreso {
                objectName: "anilloDisco"
                valor: raiz.panel.usadoFraccion
                nivel: raiz.panel.nivelDisco            // lo decide el motor, no un umbral de la ventana
                rotulo: "usado"
                lado: Kirigami.Units.gridUnit * 5
                Accessible.name: "Disco: " + raiz.panel.usadoPct + " % usado, " + raiz.panel.libre + " libres, " + raiz.panel.resumenDisco
            }
            TiraIndicadores {
                objectName: "tiraIndicadores"
                Layout.fillWidth: true
                Layout.fillHeight: false
                Layout.alignment: Qt.AlignVCenter
                anchoMinimo: Kirigami.Units.gridUnit * 10
                indicadores: raiz.panel.indicadores
            }
        }

        // ── las tareas: lo que de verdad hicieron ───────────────────────────────────────────────────────────────
        Kirigami.ListSectionHeader {
            Layout.fillWidth: true
            text: "Tareas programadas"
        }
        Repeater {
            model: raiz.panel.unidades
            delegate: RowLayout {
                id: unidad
                required property var model
                Layout.fillWidth: true
                Layout.fillHeight: false
                Layout.leftMargin: Diseno.margenPagina
                Layout.rightMargin: Diseno.margenPagina
                spacing: Diseno.holgado
                Accessible.role: Accessible.ListItem
                Accessible.name: model.nombre + ": " + model.estado + ". " + model.que + (model.detalle ? ". " + model.detalle : "")
                                 + (model.instalada ? ". Próxima corrida: " + model.proxima + "; última: " + model.ultima : "")
                Item {          // el estado, siempre en la misma columna: con palabra además de color
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 7
                    implicitHeight: etiqueta.implicitHeight
                    EtiquetaNivel { id: etiqueta; text: unidad.model.estado; nivel: unidad.model.nivel }
                }
                QQC2.Label {
                    text: unidad.model.nombre
                    font: Kirigami.Theme.fixedWidthFont
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 12
                    elide: Text.ElideRight
                    HoverHandler { id: sobreNombre }
                    QQC2.ToolTip.text: unidad.model.que          // qué hace la tarea: a demanda, no en la fila
                    QQC2.ToolTip.visible: sobreNombre.hovered
                    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                }
                QQC2.Label {
                    id: detalle
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    text: unidad.model.detalle
                    color: unidad.model.sana ? Kirigami.Theme.disabledTextColor : Kirigami.Theme.textColor
                    HoverHandler { id: sobreDetalle }
                    QQC2.ToolTip.text: text
                    QQC2.ToolTip.visible: sobreDetalle.hovered && detalle.truncated
                    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                }
                QQC2.Label {
                    text: unidad.model.instalada ? unidad.model.proxima : "—"
                    color: Kirigami.Theme.disabledTextColor
                    font.features: { "tnum": 1 }
                    horizontalAlignment: Text.AlignRight
                    HoverHandler { id: sobreProxima }
                    QQC2.ToolTip.text: "Última: " + unidad.model.ultima + " · " + unidad.model.calendario
                    QQC2.ToolTip.visible: sobreProxima.hovered && unidad.model.instalada
                    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                }
            }
        }

        // ── lo que se puede retirar ─────────────────────────────────────────────────────────────────────────────
        Kirigami.ListSectionHeader {
            Layout.fillWidth: true
            Layout.topMargin: Diseno.ajustado
            text: raiz.panel.tituloRetirable
        }
        QQC2.ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            ListView {
                id: lista
                objectName: "listaEntradas"
                clip: true
                model: raiz.panel.entradas
                currentIndex: -1
                activeFocusOnTab: true
                keyNavigationEnabled: true
                highlightFollowsCurrentItem: false
                Accessible.role: Accessible.List
                Accessible.name: "Lo que se puede retirar"
                Accessible.description: "Flechas para elegir una entrada; Intro la simula sola, Suprimir la retira sola tras confirmar, Escape la suelta."

                // la elegida es del controlador (también la usan el menú y la paleta); el índice la sigue
                function sincronizar() {
                    const filas = raiz.panel.entradas.todas()
                    lista.currentIndex = filas.findIndex(f => f.id === raiz.panel.elegida)
                }
                onCurrentIndexChanged: if (activeFocus && currentItem && currentItem.idEntrada !== raiz.panel.elegida) raiz.panel.elegir(currentItem.idEntrada)
                onActiveFocusChanged: if (activeFocus && currentIndex < 0 && count > 0 && raiz.panel.elegida === "") currentIndex = 0
                Connections {
                    target: raiz.panel
                    function onElegidaCambiada() { lista.sincronizar() }
                    function onCambiado() { lista.sincronizar() }
                }
                Keys.onReturnPressed: if (raiz.panel.elegida !== "") raiz.acciones.ejecutar("disco.simular_elegida")
                Keys.onEnterPressed: if (raiz.panel.elegida !== "") raiz.acciones.ejecutar("disco.simular_elegida")
                Keys.onDeletePressed: if (raiz.panel.elegida !== "") raiz.acciones.ejecutar("disco.limpiar_elegida")
                Keys.onEscapePressed: raiz.panel.elegir("")

                header: Item {
                    width: lista.width
                    height: vacio.visible ? vacio.implicitHeight + Diseno.seccion : 0
                    Kirigami.PlaceholderMessage {
                        id: vacio
                        visible: lista.count === 0
                        anchors.centerIn: parent
                        width: parent.width - Diseno.seccion * 2
                        icon.name: "checkmark"
                        text: "Nada que retirar"
                    }
                }

                delegate: QQC2.ItemDelegate {
                    id: fila
                    required property var model
                    required property int index
                    readonly property string idEntrada: model.id
                    readonly property bool elegida: model.id === raiz.panel.elegida
                    objectName: "entrada-" + model.id
                    width: ListView.view.width
                    hoverEnabled: true
                    focusPolicy: Qt.NoFocus              // el foco es de la lista: un tabulador, no uno por fila
                    leftInset: Diseno.ajustado
                    rightInset: Diseno.ajustado
                    leftPadding: Diseno.margenPagina
                    rightPadding: Diseno.margenPagina
                    topPadding: Diseno.ajustado
                    bottomPadding: Diseno.ajustado
                    background: FondoSeleccion {
                        elegida: fila.elegida
                        sobre: fila.hovered
                        pulsada: fila.pressed
                        foco: lista.activeFocus && fila.ListView.isCurrentItem
                    }
                    onClicked: {
                        lista.forceActiveFocus()
                        raiz.panel.elegir(fila.elegida ? "" : model.id)
                    }
                    Accessible.role: Accessible.ListItem
                    Accessible.name: model.id + ": " + model.libera + " en " + model.elementos + " elementos. " + model.que
                                     + (model.pideRoot ? ". Pide root: lo retira su tarea del sistema" : "")
                                     + (fila.elegida ? ". Elegida" : "")

                    contentItem: ColumnLayout {
                        spacing: Diseno.ajustado
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: Diseno.holgado
                            QQC2.Label {
                                text: fila.model.id
                                font: Kirigami.Theme.fixedWidthFont
                                Layout.preferredWidth: Kirigami.Units.gridUnit * 9
                                elide: Text.ElideRight
                            }
                            QQC2.Label {
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                                color: Kirigami.Theme.disabledTextColor
                                text: fila.elegida ? "" : fila.model.que          // elegida, la descripción va entera debajo
                            }
                            EtiquetaNivel {
                                visible: fila.model.pideRoot
                                text: "pide root"
                                nivel: "neutro"
                            }
                            BarraMedida {
                                Layout.fillWidth: false
                                Layout.preferredWidth: Kirigami.Units.gridUnit * 8
                                Layout.maximumWidth: Kirigami.Units.gridUnit * 8
                                valor: fila.model.fraccion
                                nivel: "activo"
                                descripcion: "Frente a la entrada mayor"
                                Accessible.ignored: true                           // la cifra ya está en el nombre de la fila
                            }
                            QQC2.Label {
                                text: fila.model.libera
                                font.features: { "tnum": 1 }
                                font.weight: Font.DemiBold
                                horizontalAlignment: Text.AlignRight
                                Layout.preferredWidth: Kirigami.Units.gridUnit * 5
                            }
                        }
                        // el detalle de la elegida: la descripción entera y sus dos órdenes, sin tapar la lista
                        QQC2.Label {
                            visible: fila.elegida
                            Layout.fillWidth: true
                            Layout.maximumWidth: Diseno.anchoLectura
                            wrapMode: Text.WordWrap
                            text: fila.model.que + " · " + fila.model.elementos + (fila.model.elementos === 1 ? " elemento" : " elementos")
                        }
                        RowLayout {
                            visible: fila.elegida
                            spacing: Diseno.holgado
                            BotonAccion {
                                objectName: "botonSimularElegida"
                                accion: raiz.acciones.accion("disco.simular_elegida")
                                text: "Simular"
                                plano: false
                                focusPolicy: Qt.NoFocus          // con el teclado, Intro sobre la fila
                            }
                            BotonAccion {
                                objectName: "botonRetirarElegida"
                                accion: raiz.acciones.accion("disco.limpiar_elegida")
                                text: "Retirar…"
                                plano: false
                                focusPolicy: Qt.NoFocus          // con el teclado, Suprimir sobre la fila
                            }
                        }
                    }
                }

                // lo que hoy no actúa: plegado, porque casi siempre son la mayoría y no piden nada
                footer: ColumnLayout {
                    width: lista.width
                    spacing: 0
                    QQC2.ToolButton {
                        objectName: "botonInactivas"
                        visible: raiz.panel.cuantasInactivas > 0
                        Layout.leftMargin: Diseno.ajustado
                        Layout.topMargin: Diseno.ajustado
                        icon.name: raiz.inactivasAbiertas ? "arrow-down" : "arrow-right"
                        text: "No actúan: " + raiz.panel.cuantasInactivas
                        checkable: true
                        checked: raiz.inactivasAbiertas
                        onToggled: raiz.inactivasAbiertas = checked
                        Accessible.name: text + (raiz.inactivasAbiertas ? ", desplegado" : ", plegado")
                        QQC2.ToolTip.text: raiz.inactivasAbiertas ? "Ocultar" : "Ver por qué"
                        QQC2.ToolTip.visible: hovered
                        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                    }
                    Repeater {
                        model: raiz.inactivasAbiertas ? raiz.panel.inactivas : null
                        delegate: RowLayout {
                            id: inactiva
                            required property var model
                            objectName: "inactiva-" + model.id
                            Layout.fillWidth: true
                            Layout.leftMargin: Diseno.margenPagina + Diseno.ajustado
                            Layout.rightMargin: Diseno.margenPagina + Diseno.ajustado
                            Layout.topMargin: Diseno.ajustado
                            spacing: Diseno.holgado
                            Accessible.role: Accessible.ListItem
                            Accessible.name: model.id + ", no actúa: " + model.motivo + ". " + model.que
                            QQC2.Label {
                                text: inactiva.model.id
                                font: Kirigami.Theme.fixedWidthFont
                                color: Kirigami.Theme.disabledTextColor
                                Layout.preferredWidth: Kirigami.Units.gridUnit * 9
                                Layout.alignment: Qt.AlignTop
                                elide: Text.ElideRight
                            }
                            QQC2.Label {
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap                             // entero: antes se cortaba sin ayuda
                                textFormat: Text.PlainText
                                text: inactiva.model.motivo
                                HoverHandler { id: sobreInactiva }
                                QQC2.ToolTip.text: inactiva.model.que
                                QQC2.ToolTip.visible: sobreInactiva.hovered
                                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                                color: Kirigami.Theme.disabledTextColor
                            }
                        }
                    }
                    Item { Layout.preferredHeight: Diseno.holgado }
                }
            }
        }
    }
}
