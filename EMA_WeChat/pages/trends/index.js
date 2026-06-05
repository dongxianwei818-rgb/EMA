var ema = require('../../utils/ema');
var tracker = require('../../utils/tracker');
var risk = require('../../utils/risk');

var TREND_METRICS = [
  { id: 'mood', label: '心情' },
  { id: 'stress', label: '压力' },
  { id: 'anxiety', label: '焦虑' },
  { id: 'sleep', label: '睡眠' },
];

var DAY_COUNT = 7;

function formatShortDate(dateStr) {
  var parts = dateStr.split('-');
  if (parts.length !== 3) return dateStr;
  return Number(parts[1]) + '/' + Number(parts[2]);
}

function getDateKey(d) {
  var m = d.getMonth() + 1;
  var day = d.getDate();
  return d.getFullYear() + '-' + (m < 10 ? '0' : '') + m + '-' + (day < 10 ? '0' : '') + day;
}

function buildDateKeys(count) {
  var keys = [];
  for (var i = count - 1; i >= 0; i--) {
    var d = new Date();
    d.setDate(d.getDate() - i);
    keys.push(getDateKey(d));
  }
  return keys;
}

function pickDailyQuestionnaireScores(submissions, dateKeys) {
  var byDate = {};
  submissions.forEach(function (item) {
    if (item.type !== 'questionnaire' || !item.date || !item.payload) return;
    if (!byDate[item.date] || (item.at && item.at > byDate[item.date].at)) {
      byDate[item.date] = item;
    }
  });
  return dateKeys.map(function (date) {
    var item = byDate[date];
    var answers = item && item.payload ? item.payload.answers || {} : {};
    return {
      date: date,
      dateLabel: formatShortDate(date),
      hasData: !!item,
      answers: answers,
    };
  });
}

function buildMetricTrend(days, metricId) {
  return days.map(function (day) {
    var value = day.hasData ? day.answers[metricId] : null;
    var num = value === '' || value == null ? null : Number(value);
    return {
      dateLabel: day.dateLabel,
      value: num,
      hasData: num != null && !isNaN(num),
      barWidth: num != null && !isNaN(num) ? Math.round((num / 10) * 100) : 0,
    };
  });
}

function buildStepsTrend(hist, dateKeys) {
  var map = {};
  (hist || []).forEach(function (item) {
    map[item.date] = item.steps;
  });
  var maxSteps = 0;
  dateKeys.forEach(function (date) {
    var steps = map[date];
    if (steps != null && steps > maxSteps) maxSteps = steps;
  });
  if (!maxSteps) maxSteps = 1;
  return dateKeys.map(function (date) {
    var steps = map[date];
    var hasData = steps != null;
    return {
      dateLabel: formatShortDate(date),
      steps: hasData ? steps : null,
      hasData: hasData,
      barWidth: hasData ? Math.round((steps / maxSteps) * 100) : 0,
    };
  });
}

Page({
  data: {
    hasData: false,
    risk: {},
    metrics: [],
    stepsTrend: [],
    stepsAnalytics: {},
    stats: {},
    dayCount: DAY_COUNT,
  },

  onShow: function () {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) {
      this.getTabBar().setData({ selected: 2 });
    }
    tracker.trackEvent('trends', 'view');
    this.refresh();
  },

  refresh: function () {
    var dateKeys = buildDateKeys(DAY_COUNT);
    var days = pickDailyQuestionnaireScores(ema.getSubmissions(), dateKeys);
    var metrics = TREND_METRICS.map(function (metric) {
      return {
        id: metric.id,
        label: metric.label,
        points: buildMetricTrend(days, metric.id),
      };
    });
    var stepsAnalytics = ema.getStepsAnalytics();
    var stepsTrend = buildStepsTrend(stepsAnalytics.hist, dateKeys);
    var hasData = days.some(function (d) { return d.hasData; }) || stepsTrend.some(function (d) { return d.hasData; });
    var riskInfo = risk.getRiskAssessment();

    this.setData({
      hasData: hasData,
      risk: riskInfo,
      metrics: metrics,
      stepsTrend: stepsTrend,
      stepsAnalytics: stepsAnalytics,
      stats: tracker.getBehaviorStats(),
    });
  },
});
