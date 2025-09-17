function selectOriginPackage(package) {
    selectPackageGeneral(package)
}

function selectPackageGeneral(package) {
    localStorage.setItem("selected_package", package);
    // Commentout below code because already called in `selectPackageGeneralNew()`
    // if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('product_click', package);
    // if (window.sendGTMEvent) sendGTMEvent('product_click', package);
    if(window.selectPackageGeneralNew) return window.selectPackageGeneralNew(package);
    else alert('Something went wrong! Please contact support@elsanow.io!')
}