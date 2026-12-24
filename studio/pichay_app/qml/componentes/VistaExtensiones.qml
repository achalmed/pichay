// VistaExtensiones — qué tipos de archivo ocupan la carpeta: las doce extensiones que más pesan, cada una con su
// barra (del color de su categoría) y su tamaño al lado; las categorías con su parte del total; y la tabla completa.
// Hasta el 2026-12-24 las doce iban en un gráfico de barras verticales en MB: las etiquetas del eje se encabalgaban,
// lo que pesaba pocos KB no se veía y la escala no era la de los datos. En filas, la etiqueta va con su barra, la
// unidad se adapta a cada cifra y las longitudes se comparan sobre una escala común.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.SplitView {
    id: raiz
    property var mapa
    readonly property ColoresCategoria colores: ColoresCategoria {}
    orientation: Qt.Horizontal

    ColumnLayout {
        QQC2.SplitView.fillWidth: true
        spacing: 0
        Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Las doce extensiones que más ocupan" }
        Kirigami.PlaceholderMessage {
            visible: !raiz.mapa.hayAnalisis
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: Kirigami.Units.gridUnit * 2
            icon.name: "office-chart-bar"
            text: "Sin analizar"
            explanation: "«Analizar la carpeta» (Ctrl+M o F5) la recorre y dice qué tipos de archivo la ocupan."
        }
        Repeater {
            model: raiz.mapa.barrasExtensiones
            delegate: RowLayout {
                id: barra
                required property var modelData
                objectName: "extension-" + modelData.ext
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing
                Layout.rightMargin: Kirigami.Units.largeSpacing
                Layout.topMargin: Kirigami.Units.smallSpacing
                spacing: Kirigami.Units.largeSpacing
                Accessible.role: Accessible.ListItem
                Accessible.name: modelData.ext + ": " + modelData.texto + ", " + modelData.porcentaje + ", en " + modelData.archivos + " archivos"
                QQC2.Label { text: barra.modelData.ext; font: Kirigami.Theme.fixedWidthFont; elide: Text.ElideRight; Layout.preferredWidth: Kirigami.Units.gridUnit * 7 }
                Item {
                    Layout.fillWidth: true
                    implicitHeight: Kirigami.Units.smallSpacing * 2
                    Rectangle { anchors.fill: parent; radius: height / 2; color: Qt.alpha(Kirigami.Theme.textColor, 0.08) }
                    Rectangle { width: Math.max(height, parent.width * barra.modelData.fraccion); height: parent.height; radius: height / 2; color: Qt.alpha(raiz.colores.color(barra.modelData.categoria), 0.85) }
                }
                QQC2.Label { text: barra.modelData.texto; font.features: { "tnum": 1 }; horizontalAlignment: Text.AlignRight; Layout.preferredWidth: Kirigami.Units.gridUnit * 5 }
                QQC2.Label { text: barra.modelData.porcentaje; font.features: { "tnum": 1 }; color: Kirigami.Theme.disabledTextColor; horizontalAlignment: Text.AlignRight; Layout.preferredWidth: Kirigami.Units.gridUnit * 3.5 }
            }
        }
        Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Por categoría"; visible: raiz.mapa.hayAnalisis }
        Repeater {
            model: raiz.mapa.categorias
            delegate: RowLayout {
                required property string categoria
                required property string nombre
                required property string texto
                required property real fraccion
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing
                Layout.rightMargin: Kirigami.Units.largeSpacing
                Layout.topMargin: Kirigami.Units.smallSpacing / 2
                spacing: Kirigami.Units.largeSpacing
                QQC2.Label { text: nombre; Layout.preferredWidth: Kirigami.Units.gridUnit * 7 }
                // la cifra junto a su barra (antes, al otro extremo de la fila)
                QQC2.Label { text: texto; color: Kirigami.Theme.disabledTextColor; font.features: { "tnum": 1 }; Layout.preferredWidth: Kirigami.Units.gridUnit * 9; horizontalAlignment: Text.AlignRight }
                Item {
                    Layout.fillWidth: true
                    implicitHeight: Kirigami.Units.smallSpacing * 2
                    Rectangle { anchors.fill: parent; radius: height / 2; color: Qt.alpha(Kirigami.Theme.textColor, 0.08) }
                    Rectangle { width: Math.max(height, parent.width * fraccion); height: parent.height; radius: height / 2; color: Qt.alpha(raiz.colores.color(categoria), 0.85) }
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
    ColumnLayout {
        QQC2.SplitView.preferredWidth: Kirigami.Units.gridUnit * 28
        spacing: 0
        QQC2.ToolBar {
            Layout.fillWidth: true
            RowLayout {
                anchors.fill: parent
                QQC2.Label { text: "Todas las extensiones"; font.bold: true; Layout.fillWidth: true; Layout.leftMargin: Kirigami.Units.smallSpacing }
            }
        }
        TablaDatos {
            Layout.fillWidth: true
            Layout.fillHeight: true
            modelo: raiz.mapa.extensiones
            Accessible.name: "Todas las extensiones de la carpeta, con su tamaño y cuántos archivos"
            mensajeVacio: "Sin analizar"
            columnas: [{ ancho: 0, minimo: 6, mono: true }, { ancho: 6.5, secundaria: true }, { ancho: 4, alinear: "derecha" }, { ancho: 5, alinear: "derecha", mono: true }, { ancho: 4, alinear: "derecha", secundaria: true }]
        }
    }
}
