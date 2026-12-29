import QtQuick

Item {
    id: root
    property real size: 26
    width: size
    height: size
    implicitWidth: size
    implicitHeight: size

    Image {
        anchors.fill: parent
        // Full-bleed artwork without platform margin/shadow so it matches the app icon.
        source: Qt.resolvedUrl("../../assets/app_icon_windows.png")
        sourceSize: Qt.size(Math.max(64, Math.round(root.size * 4)), Math.max(64, Math.round(root.size * 4)))
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
    }
}
