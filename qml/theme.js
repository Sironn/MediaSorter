.pragma library

var paper = "#E7EAE5"
var surface = "#F4F5F1"
var surfaceHigh = "#FCFCF9"
var deck = "#F5F6F2"
var ink = "#121719"
var inkSoft = "#445155"
var inkFaint = "#748083"
var line = "#CFD6CF"
var lineStrong = "#B3BDB6"
var cobalt = "#254FD8"
var cobaltDeep = "#1B3EB2"
var cobaltSoft = "#DCE5FB"
var cobaltWash = "#B8C9F5"
var cobaltBright = "#7E9BFF"
var stage = "#0A0D0F"
var stageSoft = "#141A1D"
var cream = "#F7F3EA"
var danger = "#BB442E"
var dangerDeep = "#98341F"
var dangerSoft = "#F6E2DA"
var ochre = "#A96E18"
var vermilion = "#C24E2E"
var teal = "#1B7670"
var plum = "#6E4DA3"
var forest = "#3D7349"
var slate = "#486378"
var rose = "#AC4767"
var success = "#1F7658"

var slotColors = ({
    "cobalt": "#254FD8",
    "ochre": "#A96E18",
    "vermilion": "#C24E2E",
    "teal": "#1B7670",
    "plum": "#6E4DA3",
    "forest": "#3D7349",
    "slate": "#486378",
    "rose": "#AC4767"
})

function slotColor(name) {
    return slotColors[name] || cobalt
}

function formatTime(ms) {
    if (!ms || ms < 0) ms = 0
    var total = Math.floor(ms / 1000)
    var h = Math.floor(total / 3600)
    var m = Math.floor((total % 3600) / 60)
    var s = total % 60
    if (h > 0) {
        return h + ":" + (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s
    }
    return (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s
}
