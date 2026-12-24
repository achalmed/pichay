// MenuRuta — el menú de una ruta del mapa: abrir con su aplicación, mostrar en Dolphin (señalada), usar como carpeta
// de análisis (si es carpeta), copiar la ruta. Abrir y mostrar los hace el `Escritorio` de gui-comun (con su error
// presentable si no se puede); la carpeta y el portapapeles, el controlador del mapa. Hasta el 2026-12-24 llamaba a
// `studio.espacio`, el controlador de filesystem-studio, que aquí no existe: las cuatro órdenes fallaban al pulsarlas.
import QtQuick
import QtQuick.Controls as QQC2

QQC2.Menu {
    id: menu
    objectName: "menuRuta"
    property string ruta: ""
    property bool carpeta: false
    property var mapa
    property var escritorio
    function abrirEn(ruta, carpeta) { menu.ruta = ruta; menu.carpeta = !!carpeta; popup() }
    QQC2.MenuItem { objectName: "menuRutaAbrir"; text: "Abrir con su aplicación"; icon.name: "document-open"; onTriggered: menu.escritorio.abrirConAplicacion(menu.ruta) }
    QQC2.MenuItem { objectName: "menuRutaDolphin"; text: "Mostrar en Dolphin"; icon.name: "folder-open-symbolic"; onTriggered: menu.escritorio.mostrarEnDolphin(menu.ruta) }
    QQC2.MenuItem { objectName: "menuRutaUsar"; visible: menu.carpeta; height: visible ? implicitHeight : 0; text: "Usar como carpeta de análisis"; icon.name: "folder-open"; onTriggered: menu.mapa.fijarCarpeta(menu.ruta) }
    QQC2.MenuSeparator {}
    QQC2.MenuItem { objectName: "menuRutaCopiar"; text: "Copiar la ruta"; icon.name: "edit-copy"; onTriggered: menu.mapa.copiarRuta(menu.ruta) }
}
