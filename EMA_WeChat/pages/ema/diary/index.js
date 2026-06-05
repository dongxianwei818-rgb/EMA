var C = require("../../../utils/constants");
var ema = require("../../../utils/ema");
var emaDiary = require("../../../utils/ema_diary");
var tracker = require("../../../utils/tracker");

Page({
  data: {
    prompt: "",
    text: "",
    len: 0,
    valid: false,
    minLen: C.DIARY_MIN,
    maxLen: C.DIARY_MAX,
  },
  onLoad: function () {
    tracker.trackEvent("diary", "view");
    tracker.startTaskTimer("diary");
    var idx = new Date().getDate() % C.DIARY_PROMPTS.length;
    this.setData({ prompt: C.DIARY_PROMPTS.join("\n") });
  },
  onInput: function (e) {
    var text = e.detail.value || "";
    var len = text.length;
    this.setData({
      text: text,
      len: len,
      valid: len >= C.DIARY_MIN && len <= C.DIARY_MAX,
    });
  },
  onSubmit: function () {
    if (!this.data.valid) return;
    var that = this;
    var at = Date.now();
    ema.markTaskDone("diary");
    ema.saveSubmission("diary", {
      text: that.data.text,
      prompt: that.data.prompt,
    });
    tracker.endTaskTimer("diary");
    tracker.trackEvent("diary", "submit", { length: that.data.len });
    emaDiary
      .submitDiaryLog(that.data.text, that.data.len, at, ema.getCurrentSessionId(), ema.getTodayKey())
      .then(function () {
        wx.showToast({ title: "已提交", icon: "success" });
        var next = ema.getNextTaskRoute();
        setTimeout(function () {
          if (next) wx.redirectTo({ url: next });
          else wx.switchTab({ url: "/pages/home/index" });
        }, 500);
      })
      .catch(function (err) {
        console.warn("文本日志提交失败", err);
        wx.showToast({ title: err.message || "提交失败", icon: "none" });
      });
  },
});
