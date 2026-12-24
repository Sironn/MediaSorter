import QtQuick
import QtQuick.Effects
import "../theme.js" as Theme

Item {
    id: root

    property string name: "play"
    property color color: Theme.ink
    property real size: 18
    property real weight: 1.7

    width: size
    height: size
    implicitWidth: size
    implicitHeight: size

    Image {
        id: glyph
        anchors.fill: parent
        visible: false
        source: root.name !== "" ? "../../assets/icons/" + root.name + ".svg" : ""
        sourceSize: Qt.size(Math.max(64, Math.round(root.size * 3)), Math.max(64, Math.round(root.size * 3)))
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        cache: true
    }

    MultiEffect {
        anchors.fill: parent
        source: glyph
        autoPaddingEnabled: false
        colorization: 1.0
        colorizationColor: root.color
    }
}
