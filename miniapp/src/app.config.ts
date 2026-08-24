export default defineAppConfig({
  pages: [
    'pages/home/index',
    'pages/buckets/index',
    'pages/ledger/index',
    'pages/analysis/index',
    'pages/spend/nl/index',
    'pages/income/allocate/index',
    'pages/ledger/edit/index',
    'pages/buckets/edit/index',
    'pages/analysis/detail/index',
  ],
  window: {
    backgroundTextStyle: 'light',
    navigationBarBackgroundColor: '#ffffff',
    navigationBarTitleText: 'FinPilot',
    navigationBarTextStyle: 'black',
    backgroundColor: '#f5f7fb',
  },
  networkTimeout: {
    request: 60000,
    connectSocket: 60000,
    uploadFile: 60000,
    downloadFile: 60000,
  },
  tabBar: {
    color: '#9ca3af',
    selectedColor: '#2f54eb',
    backgroundColor: '#ffffff',
    borderStyle: 'black',
    list: [
      {
        pagePath: 'pages/home/index',
        text: '首页',
        iconPath: 'assets/tab/home.png',
        selectedIconPath: 'assets/tab/home-active.png',
      },
      {
        pagePath: 'pages/buckets/index',
        text: '预算仓',
        iconPath: 'assets/tab/buckets.png',
        selectedIconPath: 'assets/tab/buckets-active.png',
      },
      {
        pagePath: 'pages/ledger/index',
        text: '流水',
        iconPath: 'assets/tab/ledger.png',
        selectedIconPath: 'assets/tab/ledger-active.png',
      },
      {
        pagePath: 'pages/analysis/index',
        text: '分析',
        iconPath: 'assets/tab/analysis.png',
        selectedIconPath: 'assets/tab/analysis-active.png',
      },
    ],
  },
})
