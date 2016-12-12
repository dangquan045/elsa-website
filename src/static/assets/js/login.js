// Reedeem Voucher workflow

function showSignUp() {
	$('#login-screen').hide();
	$('#sign-up-screen').show();
}
function showLogIn() {
	$('#sign-up-screen').hide();
	$('#login-screen').show();
}

function back(currentDivId, prevDivId) {
		$('#' + currentDivId).hide();
		$('#' + prevDivId).show();
		if(currentDivId=="sign-up-screen") {
			$('#next-button-screen').hide();
		}
}

var hideoptions = {  "direction" : "left" ,  "mode" : "hide" };
var showoptions = {  "direction" : "right",  "mode" : "show" };

$('button#get-started-btn').on('click', function() {
  $('#get-started-screen').hide();
  $('#sign-up-screen').show();
  $('#next-button-screen').show();
})

// change settings if url params exist
// function checkUrl() {
//
// 	var url = window.location.href;
// 	// var field = "voucher";
// 	if(url.indexOf('?') != -1) {
// 		if(window.location.search.split("=")[0] == "?voucher")
// 		{
// 			sessionStorage.setItem("voucher-code", window.location.search.split("=")[1]);
// 			document.getElementById("voucher").value = sessionStorage.getItem("voucher-code");
// 			document.getElementById("fb_voucher").value = sessionStorage.getItem("voucher-code");
// 		}
// 		else if(window.location.search.split("=")[0] == "?server")
// 		{
// 			sessionStorage.setItem("server", window.location.search.split("=")[1]);
// 			document.getElementById("server").value = sessionStorage.getItem("server");
// 			document.getElementById("pw-server").value = sessionStorage.getItem("server");
// 		}
// 	}
// 	else {
// 		sessionStorage.clear();
// 	}
// }
// window.onload = checkUrl;
