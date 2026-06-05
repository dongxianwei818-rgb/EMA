var ema = require("./utils/ema");
var tracker = require("./utils/tracker");
var auth = require("./utils/auth");

App({
  onLaunch: function () {
    this._sessionActive = false;
    this._wasHidden = false;
    tracker.trackEvent("app", "app_launch");
    auth
      .loginWeChatUser()
      .then(function (openid) {
        console.log("WeChat user id:", openid);
        var app = getApp();
        if (app) app._sessionActive = true;

        if (!ema.hasConsent()) {
          wx.redirectTo({ url: "/pages/onboarding/consent/index" });
          return;
        }
        if (!ema.hasBaseline()) {
          wx.redirectTo({ url: "/pages/onboarding/baseline/index" });
          return;
        }
        // var sync = require("./utils/sync");
        // return sync.pushToServer().then(function (data) {
        //   console.log("数据已同步至服务端", data);
        //   if (!ema.hasConsent()) {
        //     wx.redirectTo({ url: "/pages/onboarding/consent/index" });
        //     return;
        //   }
        //   if (!ema.hasBaseline()) {
        //     wx.redirectTo({ url: "/pages/onboarding/baseline/index" });
        //     return;
        //   }
        // });
      })
      .catch(function (err) {
        console.warn("登录或同步失败", err);
      });

    // if (!ema.hasConsent()) {
    //   wx.redirectTo({ url: "/pages/onboarding/consent/index" });
    //   return;
    // }
    // if (!ema.hasBaseline()) {
    //   wx.redirectTo({ url: "/pages/onboarding/baseline/index" });
    //   return;
    // }
  },
  onShow: function () {
    if (this._wasHidden) {
      this._wasHidden = false;
      auth
        .recordLoginLog()
        .then(function () {
          var app = getApp();
          if (app) app._sessionActive = true;
        })
        .catch(function (err) {
          console.warn("记录登录失败", err);
        });
    }
  },
  onHide: function () {
    this._wasHidden = true;
    if (this._sessionActive) {
      this._sessionActive = false;
      auth.recordLogoutLog().catch(function (err) {
        console.warn("记录登出失败", err);
      });
    }
  },
  globalData: {
    weChatUserId: auth.getWeChatUserId(),
  },
});
