var C = require('../../../utils/constants');
var ema = require('../../../utils/ema');
var emaQuestionnaire = require('../../../utils/ema_questionnaire');
var tracker = require('../../../utils/tracker');

Page({
  data: { questions: C.EMA_QUESTIONS, answers: {}, startAt: 0 },
  onLoad: function () {
    tracker.trackEvent('questionnaire', 'view');
    tracker.startTaskTimer('questionnaire');
    var answers = {};
    C.EMA_QUESTIONS.forEach(function (q) {
      answers[q.id] = q.type === 'scale10' ? 5 : '';
    });
    this.setData({ answers: answers, startAt: Date.now() });
  },
  onScale: function (e) {
    var id = e.currentTarget.dataset.id;
    var answers = this.data.answers;
    answers[id] = e.detail.value;
    this.setData({ answers: answers });
  },
  onTernary: function (e) {
    var id = e.currentTarget.dataset.id;
    var answers = this.data.answers;
    answers[id] = e.detail.value;
    this.setData({ answers: answers });
  },
  onSubmit: function () {
    var that = this;
    var a = that.data.answers;
    if (!a.negative) {
      wx.showToast({ title: '请回答消极想法条目', icon: 'none' });
      return;
    }
    var sec = Math.round((Date.now() - that.data.startAt) / 1000);
    var at = Date.now();
    ema.markTaskDone('questionnaire');
    ema.saveSubmission('questionnaire', { answers: a, durationSec: sec });
    tracker.endTaskTimer('questionnaire');
    tracker.trackEvent('questionnaire', 'submit', {
      durationSec: sec,
      sessionId: ema.getCurrentSessionId(),
    });
    emaQuestionnaire
      .submitQuestionnaireLog(a, at, ema.getCurrentSessionId(), ema.getTodayKey(), sec)
      .then(function () {
        wx.showToast({ title: '已提交', icon: 'success' });
        var next = ema.getNextTaskRoute();
        setTimeout(function () {
          if (next) wx.redirectTo({ url: next });
          else wx.switchTab({ url: '/pages/home/index' });
        }, 500);
      })
      .catch(function (err) {
        console.warn('EMA 问卷提交失败', err);
        wx.showToast({ title: err.message || '提交失败', icon: 'none' });
      });
  },
});
