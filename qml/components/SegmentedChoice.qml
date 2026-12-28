import QtQuick
import QtQuick.Controls
import "../theme.js" as Theme

Item {
    id: root
    objectName: "segmentedChoice"

    property var options: []
    property string value: ""

    signal chosen(string nextValue)

    implicitWidth: 256
    implicitHeight: 34

    Rectangle {
        anchors.fill: parent
        radius: 7
        color: Theme.paper
        border.width: 1
        border.color: Theme.line
    }

    Row {
        anchors.fill: parent
        anchors.margins: 3
        spacing: 3

        Repeater {
            model: root.options
            Button {
                id: choice
                readonly property bool selected: root.value === modelData.value
                width: (root.width - 6 - 3 * Math.max(0, root.options.length - 1)) / Math.max(1, root.options.length)
                height: parent.height
                padding: 0
                hoverEnabled: true
                focusPolicy: Qt.StrongFocus
                background: Rectangle {
                    radius: 4
                    color: choice.selected
                           ? (choice.down ? Theme.cobaltDeep : (choice.hovered ? "#1E45C4" : Theme.cobalt))
                           : (choice.hovered ? Qt.rgba(0.07, 0.09, 0.1, 0.06) : "transparent")
                    border.width: choice.activeFocus && !choice.selected ? 2 : 0
                    border.color: Theme.cobalt
                    Behavior on color { ColorAnimation { duration: 110 } }
                }
                contentItem: Item {
                    Text {
                        anchors.centerIn: parent
                        text: modelData.label
                        color: choice.selected ? Theme.cream : Theme.inkSoft
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                    }
                }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                onClicked: root.chosen(modelData.value)
            }
        }
    }
}
