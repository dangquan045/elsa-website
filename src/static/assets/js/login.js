// Reedeem Voucher workflow
(function(){
	var password = document.querySelector('.password');
	var helperText = {
			charLength: document.querySelector('.helper-text .length'),
			lowercase: document.querySelector('.helper-text .lowercase'),
			uppercase: document.querySelector('.helper-text .uppercase'),
			special: document.querySelector('.helper-text .special')
	};

	var pattern = {
		charLength: function() {
				if( password.value.length >= 6 ) {
						return true;
				}
		},
		lowercase: function() {
				var regex = /^(?=.*[a-z]).+$/;
				if( regex.test(password.value) ) {
						return true;
				}
		},
		uppercase: function() {
				var regex = /^(?=.*[A-Z]).+$/;
				if( regex.test(password.value) ) {
						return true;
				}
		},
		special: function() {
				var regex = /^(?=.*[0-9]).+$/;
				if( regex.test(password.value) ) {
						return true;
				}
		}
	};
	function patternTest(pattern, response) {
			if(pattern) {
					addClass(response, 'valid');
			} else {
					removeClass(response, 'valid');
					addClass(response, 'invalid');
			}
	}

	function addClass(el, className) {
			if (el.classList) {
					el.classList.add(className);
			} else {
					el.className += ' ' + className;
			}
	}

	function removeClass(el, className) {
			if (el.classList) {
					el.classList.remove(className);
			} else {
					el.className = el.className.replace(new RegExp('(^|\\b)' + className.split(' ').join('|') + '(\\b|$)', 'gi'), ' ');
			}
	}

	function hasClass(el, className) {
			if (el.classList) {
					console.log(el.classList);
					return el.classList.contains(className);
			} else {
					new RegExp('(^| )' + className + '( |$)', 'gi').test(el.className);
			}
	}
	password.addEventListener('keyup', testPassword);

	function testPassword(){
		patternTest( pattern.charLength(), helperText.charLength );
		patternTest( pattern.lowercase(), helperText.lowercase );
		patternTest( pattern.uppercase(), helperText.uppercase );
		patternTest( pattern.special(), helperText.special );
		if( hasClass(helperText.charLength, 'valid') &&
				hasClass(helperText.lowercase, 'valid') &&
				hasClass(helperText.uppercase, 'valid') &&
				hasClass(helperText.special, 'valid')
		) {
				addClass(password.parentElement, 'valid');
				return true;
		}
		else {
				removeClass(password.parentElement, 'valid');
				return false;
		}
	}
	$("#signup-form").submit(function(event) {
		if(!testPassword()) {
				event.preventDefault();
				console.log("preventing dedault");
				$("#pw-error").text("Password must: contains 6 characters, 1 uppercase, 1 lowercase, 1 number");
				// alert("")
		}
	});


})();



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
