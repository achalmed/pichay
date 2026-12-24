// VistaMapa — el instrumento principal, con la forma aprobada el 2026-11-18 (como Filelight): mandan los **anillos del
// espacio** de la carpeta actual (sunburst; tocar un anillo entra en esa carpeta, el centro sube) y, a la derecha, **lo
// más pesado** de mayor a menor con su barra, del mismo color que su segmento del primer anillo. La ruta, como migas,
// está arriba en la ventana (Main.qml). Lo de antes sigue a mano: el espacio en rectángulos (treemap, como WizTree),
// colorear por tipo de archivo con su leyenda y el árbol de carpetas con tamaño y porcentaje (plegado por omisión;
// ordenable por cabecera). Los archivos se eligen y tienen su menú (abrir, Dolphin, copiar).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import QtCore
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.SplitView {
    id: raiz

    property var mapa
    property var escritorio                         // el `Escritorio` de gui-comun: abrir y mostrar en Dolphin
    property string elegido: ""
    property string forma: "anillos"                // anillos · rectangulos
    property string modo: "carpeta"                 // el color de los anillos: carpeta (como Filelight) · tipo
    property bool conArbol: false                   // el árbol de carpetas a la izquierda
    readonly property ColoresCategoria colores: ColoresCategoria {}
    readonly property bool porCarpeta: forma === "anillos" && modo === "carpeta"
    Settings { category: "mapa"; property alias vista: raiz.forma; property alias modo: raiz.modo; property alias arbol: raiz.conArbol }
    orientation: Qt.Horizontal

    function elegir(ruta, carpeta) { if (carpeta) raiz.mapa.irA(ruta); else raiz.elegido = ruta }
    // lo elegido, o la carpeta que se mira: lo que señalan «Mostrar en Dolphin» (Ctrl+D) y el menú «Más»
    // «raiz.mapa», no «mapa»: en este archivo hay un id «mapa» (el dibujo de rectángulos) y un id gana a una propiedad
    readonly property string rutaActiva: elegido || (raiz.mapa && raiz.mapa.nodoActual && raiz.mapa.nodoActual.ruta ? raiz.mapa.nodoActual.ruta : "")
    function mostrarEnDolphin() { if (rutaActiva) escritorio.mostrarEnDolphin(rutaActiva) }
    Connections { target: raiz.mapa; function onActualCambiado() { raiz.elegido = "" } }
    // el color de la barra de una fila de lo más pesado: el de su segmento (por carpeta) o el de su tipo
    function colorFila(rama, carpeta, categoria) {
        if (porCarpeta) return anillos.colorRama(rama)
        return carpeta ? Kirigami.Theme.highlightColor : colores.color(categoria)
    }

    ArbolDatos {
        id: arbol
        visible: raiz.conArbol
        QQC2.SplitView.preferredWidth: Kirigami.Units.gridUnit * 18
        QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 12
        modelo: raiz.mapa.arbol
        expandirAlCargar: 1
        ordenable: true
        mensajeVacio: "Sin analizar: Ctrl+M"
        iconoVacio: "folder"
        columnas: [{ ancho: 0, minimo: 8, conIcono: true }, { ancho: 4.5, alinear: "derecha", mono: true }, { ancho: 3.5, alinear: "derecha", secundaria: true }, { ancho: 3.5, alinear: "derecha", secundaria: true, estrecho: true }]
        onFilaActualCambiada: fila => { const r = raiz.mapa.rutaArbol(arbol.indiceDe(fila)); if (r) raiz.mapa.irA(r) }
    }

    ColumnLayout {
        QQC2.SplitView.fillWidth: true
        spacing: 0
        QQC2.ToolBar {
            Layout.fillWidth: true
            RowLayout {
                anchors.fill: parent
                spacing: 0
                // 2026-11-19: tres pozos (gui-comun 4.2) en vez de botones sueltos: el árbol a un lado; la forma del espacio; y,
                // en anillos, de qué es el color. Lo elegido va teñido y con borde; nada se confunde con lo de al lado
                RowLayout {
                    spacing: Kirigami.Units.largeSpacing
                    Layout.leftMargin: Kirigami.Units.smallSpacing
                    GrupoOpciones {
                        titulo: "Árbol"
                        OpcionColor {
                            icon.name: "view-list-tree"
                            descripcion: raiz.conArbol ? "Ocultar el árbol de carpetas" : "Mostrar el árbol de carpetas a la izquierda"
                            Accessible.name: "Árbol de carpetas" + (raiz.conArbol ? ", visible" : "")
                            elegida: raiz.conArbol
                            compacta: true
                            onClicked: raiz.conArbol = !raiz.conArbol
                        }
                    }
                    SelectorSegmentado {
                        titulo: "Forma del espacio"
                        compacto: true
                        opciones: [{ clave: "anillos", texto: "Anillos", icono: "view-statistics", descripcion: "El espacio en anillos (como Filelight)" },
                                   { clave: "rectangulos", texto: "Rectángulos", icono: "view-grid", descripcion: "El espacio en rectángulos (treemap)" }]
                        onElegida: clave => raiz.forma = clave
                        Binding on actual { value: raiz.forma }
                    }
                    SelectorSegmentado {
                        visible: raiz.forma === "anillos"
                        titulo: "Color de los anillos"
                        opciones: [{ clave: "carpeta", texto: "Por carpeta", descripcion: "Cada carpeta del primer anillo con su color, y lo que hay dentro, del mismo" },
                                   { clave: "tipo", texto: "Por tipo", descripcion: "Cada archivo con el color de su tipo (documentos, imágenes, código…)" }]
                        onElegida: clave => raiz.modo = clave
                        Binding on actual { value: raiz.modo }
                    }
                }
                Item { Layout.fillWidth: true }
                QQC2.Label {
                    text: raiz.mapa.nodoActual.tamano ? raiz.mapa.nodoActual.tamano + " · " + raiz.mapa.nodoActual.porcentaje + " del total" : ""
                    color: Kirigami.Theme.disabledTextColor
                    Layout.rightMargin: Kirigami.Units.smallSpacing
                }
                Boton {
                    icono: "view-refresh"; texto: "Reanalizar esta carpeta: lee de nuevo del disco toda esta rama (también lo editado en su sitio)"
                    enabled: raiz.mapa.hayAnalisis && !!raiz.mapa.nodoActual.ruta
                    onClicked: raiz.mapa.reanalizarCarpeta(raiz.mapa.nodoActual.ruta)
                }
            }
        }
        AnillosEspacio {
            id: anillos
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: raiz.forma === "anillos"
            modo: raiz.modo
            mapa: raiz.mapa
            elegido: raiz.elegido
            onElegir: (ruta, carpeta) => raiz.elegir(ruta, carpeta)
            onMenu: (ruta, carpeta) => menuRuta.abrirEn(ruta, carpeta)
        }
        MapaEspacio {
            id: mapa
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: raiz.forma === "rectangulos"
            mapa: raiz.mapa
            elegido: raiz.elegido
            onElegir: (ruta, carpeta) => raiz.elegir(ruta, carpeta)
            onMenu: (ruta, carpeta) => menuRuta.abrirEn(ruta, carpeta)
        }
        // la leyenda de los tipos: solo cuando el color es el del tipo (por carpeta, la leyenda es la lista de la derecha)
        Flow {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            spacing: Kirigami.Units.largeSpacing
            visible: raiz.mapa.hayAnalisis && !raiz.porCarpeta
            Repeater {
                model: raiz.mapa.categorias
                delegate: RowLayout {
                    required property string categoria
                    required property string nombre
                    required property string texto
                    spacing: Kirigami.Units.smallSpacing
                    Rectangle { width: Kirigami.Units.gridUnit * 0.7; height: width; color: Qt.alpha(raiz.colores.color(categoria), 0.75) }
                    QQC2.Label { text: nombre + " · " + texto; font: Kirigami.Theme.smallFont }
                }
            }
        }
    }

    // a la derecha: lo más pesado de la carpeta actual, de mayor a menor, con su barra
    ColumnLayout {
        QQC2.SplitView.preferredWidth: Kirigami.Units.gridUnit * 20
        QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 13
        spacing: 0
        Kirigami.Heading { level: 3; text: raiz.mapa.nodoActual.nombre || "Lo más pesado"; elide: Text.ElideMiddle; Layout.fillWidth: true; Layout.margins: Kirigami.Units.smallSpacing }
        QQC2.Label {
            visible: !!raiz.mapa.nodoActual.nombre
            text: (raiz.mapa.nodoActual.archivos || 0) + " archivos · " + (raiz.mapa.nodoActual.carpetas || 0) + " carpetas" + (raiz.mapa.nodoActual.error ? " · " + raiz.mapa.nodoActual.error : "")
            color: raiz.mapa.nodoActual.error ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.disabledTextColor
            font: Kirigami.Theme.smallFont
            Layout.leftMargin: Kirigami.Units.smallSpacing
        }
        RowLayout {
            Layout.margins: Kirigami.Units.smallSpacing
            visible: !!raiz.mapa.nodoActual.ruta
            QQC2.Button { objectName: "botonDolphin"; text: "Mostrar en Dolphin"; Accessible.name: text; icon.name: "system-file-manager"; onClicked: raiz.mostrarEnDolphin(); QQC2.ToolTip.text: "Abre Dolphin con esto señalado (Ctrl+D)"; QQC2.ToolTip.visible: hovered; QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay }
            Boton { objectName: "botonSubir"; icono: "go-up"; texto: "Subir a la carpeta que la contiene (Alt+Flecha arriba)"; enabled: raiz.mapa.hayAnalisis && !raiz.mapa.nodoActual.esRaiz; onClicked: raiz.mapa.subir() }
            Boton { objectName: "botonMasRuta"; icono: "overflow-menu"; texto: "Más órdenes para esta ruta: abrir, usar como carpeta de análisis, copiar"; onClicked: menuRuta.abrirEn(raiz.rutaActiva, !raiz.elegido) }
        }
        Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Lo más pesado" }
        ListView {
            id: lista
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            objectName: "listaPesados"
            model: raiz.mapa.contenido
            QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barraLista }
            currentIndex: -1
            activeFocusOnTab: true
            keyNavigationEnabled: true
            highlightFollowsCurrentItem: false
            onActiveFocusChanged: if (activeFocus && currentIndex < 0 && count > 0) currentIndex = 0
            // con el teclado se hace aquí lo que con el ratón en los anillos: los anillos y el treemap son de puntero
            Keys.onReturnPressed: if (currentItem) raiz.elegir(currentItem.ruta, currentItem.carpeta)
            Keys.onEnterPressed: if (currentItem) raiz.elegir(currentItem.ruta, currentItem.carpeta)
            Keys.onRightPressed: if (currentItem && currentItem.carpeta) raiz.mapa.irA(currentItem.ruta)
            Keys.onLeftPressed: raiz.mapa.subir()
            Keys.onPressed: event => {
                if (event.key === Qt.Key_Backspace) { raiz.mapa.subir(); event.accepted = true }
                else if (event.key === Qt.Key_Menu && currentItem) { menuRuta.abrirEn(currentItem.ruta, currentItem.carpeta); event.accepted = true }
            }
            Accessible.role: Accessible.List
            Accessible.name: "Lo más pesado de la carpeta actual"
            Accessible.description: "Flechas para recorrer; Intro o flecha derecha entra en una carpeta; Retroceso o flecha izquierda sube; la tecla Menú abre las órdenes de la ruta."
            delegate: QQC2.ItemDelegate {
                id: fila
                required property string nombre
                required property string ruta
                required property string texto
                required property string porcentaje
                required property real fraccion
                required property bool carpeta
                required property string categoria
                required property string icono
                required property int rama
                required property int index
                width: ListView.view.width
                highlighted: ruta === raiz.elegido
                hoverEnabled: true
                focusPolicy: Qt.NoFocus                 // el foco es de la lista: un tabulador, no uno por fila
                leftInset: Kirigami.Units.smallSpacing / 2
                rightInset: Kirigami.Units.smallSpacing / 2
                topInset: 1
                bottomInset: 1
                leftPadding: Kirigami.Units.largeSpacing
                // sitio para la barra de desplazamiento: antes tapaba el porcentaje y el final del tamaño
                rightPadding: Kirigami.Units.largeSpacing + (barraLista.visible ? barraLista.width : 0)
                background: FondoSeleccion { elegida: fila.highlighted; sobre: fila.hovered; pulsada: fila.pressed; foco: lista.activeFocus && fila.ListView.isCurrentItem }
                onClicked: { lista.currentIndex = index; lista.forceActiveFocus(); raiz.elegir(ruta, carpeta) }
                TapHandler { acceptedButtons: Qt.RightButton; onTapped: menuRuta.abrirEn(fila.ruta, fila.carpeta) }
                Accessible.name: nombre + ", " + texto + ", " + porcentaje + (carpeta ? ", carpeta: entrar" : "")
                QQC2.ToolTip.text: fila.carpeta ? "Entrar en " + fila.nombre : fila.nombre
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                contentItem: ColumnLayout {
                    spacing: Kirigami.Units.smallSpacing
                    RowLayout {
                        Kirigami.Icon { source: fila.icono; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth; Accessible.ignored: true }
                        QQC2.Label { text: fila.nombre; elide: Text.ElideMiddle; Layout.fillWidth: true; color: Kirigami.Theme.textColor; font.weight: fila.highlighted ? Font.DemiBold : Font.Normal }
                        // las cifras en la letra del texto, tabulares (antes en monoespaciada, que mezclaba dos letras)
                        QQC2.Label { text: fila.texto; font.features: { "tnum": 1 }; color: Kirigami.Theme.disabledTextColor }
                    }
                    // la barra: el carril tenue y lo que ocupa, con el color de su segmento
                    RowLayout {
                        spacing: Kirigami.Units.smallSpacing
                        Item {
                            Layout.fillWidth: true
                            implicitHeight: Kirigami.Units.smallSpacing
                            Rectangle { anchors.fill: parent; radius: height / 2; color: Qt.alpha(Kirigami.Theme.textColor, 0.08) }
                            Rectangle {
                                width: Math.max(height, parent.width * fila.fraccion)
                                height: parent.height
                                radius: height / 2
                                color: raiz.colorFila(fila.rama, fila.carpeta, fila.categoria)
                            }
                        }
                        QQC2.Label {
                            text: fila.porcentaje
                            font.pointSize: Kirigami.Theme.smallFont.pointSize
                            font.features: { "tnum": 1 }
                            color: Kirigami.Theme.disabledTextColor
                            horizontalAlignment: Text.AlignRight
                            Layout.preferredWidth: Kirigami.Units.gridUnit * 3
                        }
                    }
                }
            }
            Kirigami.PlaceholderMessage { anchors.centerIn: parent; width: parent.width - Kirigami.Units.gridUnit * 2; visible: lista.count === 0; text: raiz.mapa.hayAnalisis ? "Carpeta vacía" : "Sin analizar"; explanation: raiz.mapa.hayAnalisis ? "" : "«Analizar la carpeta» (Ctrl+M o F5) la recorre y dice qué ocupa cada cosa."; icon.name: "office-chart-pie" }
        }
    }

    MenuRuta { id: menuRuta; mapa: raiz.mapa; escritorio: raiz.escritorio }

    // un botón de la barra solo con icono: su texto va en la ayuda y en el nombre accesible
    component Boton: QQC2.ToolButton {
        property string icono: ""
        property string texto: ""
        icon.name: icono
        text: texto
        display: QQC2.AbstractButton.IconOnly
        QQC2.ToolTip.text: texto
        QQC2.ToolTip.visible: hovered
        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
        Accessible.name: texto
    }
}
