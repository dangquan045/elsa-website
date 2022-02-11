from django.conf import settings

import json
import logging
from django.http import HttpResponse
from django.views import View

logger = logging.getLogger(__name__)


class SpeechAPI(View):
    def get_data(self):
        return {
            "last_packet_index_processed": 1,
            "cur_packet_index": 2,
            "recognized_index": 12,
            "phonemes": [
                {
                    "start_index": 0,
                    "end_index": 0,
                    "text": "C",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "none",
                    "score_type": "normal",
                    "trans": "k",
                    "trans_arpabet": "K",
                    "nativeness_score": 0.99,
                    "nativeness_score_user": 0.99,
                    "start_time": 0.86,
                    "end_time": 1,
                    "start_index_ipa": 1,
                    "end_index_ipa": 1
                },
                {
                    "start_index": 1,
                    "end_index": 1,
                    "text": "O",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "none",
                    "score_type": "normal",
                    "trans": "ə",
                    "trans_arpabet": "SCHWA",
                    "nativeness_score": 0.97,
                    "nativeness_score_user": 0.97,
                    "start_time": 1,
                    "end_time": 1.09,
                    "start_index_ipa": 2,
                    "end_index_ipa": 2
                },
                {
                    "start_index": 2,
                    "end_index": 3,
                    "text": "MM",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "none",
                    "score_type": "normal",
                    "trans": "m",
                    "trans_arpabet": "M",
                    "nativeness_score": 1,
                    "nativeness_score_user": 1,
                    "start_time": 1.09,
                    "end_time": 1.16,
                    "start_index_ipa": 4,
                    "end_index_ipa": 4
                },
                {
                    "start_index": 4,
                    "end_index": 4,
                    "text": "U",
                    "per_phoneme": [
                        {
                            "error_type": "normal",
                            "error_class": "none",
                            "score_type": "normal",
                            "trans": "j",
                            "trans_arpabet": "Y",
                            "start_index_ipa": 5,
                            "end_index_ipa": 5
                        },
                        {
                            "error_type": "u - r",
                            "error_class": "substitution",
                            "score_type": "error",
                            "trans": "u",
                            "trans_arpabet": "UW",
                            "start_index_ipa": 6,
                            "end_index_ipa": 6,
                            "feedback": [
                                {
                                    "id": 288,
                                    "language": "en",
                                    "text": "Some people call /u/ (oo) a long vowel. It doesn't have to be long, but making it longer while keeping your tongue and lips tense is a helpful way to practice for some people.",
                                    "audio_link": "https://feedback.elsanow.co/eebc60a453342d9de127ea26d24a0e1814ab4f38d61301c657baf1a4ece5a06d_female.mp3"
                                }
                            ]
                        }
                    ],
                    "is_target": False,
                    "start_time": 1.16,
                    "end_time": 1.27,
                    "nativeness_score": 0.41,
                    "nativeness_score_user": 0.41,
                    "trans": "j u",
                    "trans_arpabet": "Y UW",
                    "score_type": "warning",
                    "error_type": "u - r",
                    "error_type_arpabet": "UW - R",
                    "error_class": "none substitution",
                    "feedback": [
                        {
                            "id": 288,
                            "language": "en",
                            "text": "Some people call /u/ (oo) a long vowel. It doesn't have to be long, but making it longer while keeping your tongue and lips tense is a helpful way to practice for some people.",
                            "audio_link": "https://feedback.elsanow.co/eebc60a453342d9de127ea26d24a0e1814ab4f38d61301c657baf1a4ece5a06d_female.mp3"
                        }
                    ]
                },
                {
                    "start_index": 5,
                    "end_index": 5,
                    "text": "N",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "deletion",
                    "score_type": "error",
                    "trans": "n",
                    "trans_arpabet": "N",
                    "nativeness_score": 0,
                    "nativeness_score_user": 0,
                    "start_time": 1.27,
                    "end_time": 1.3,
                    "start_index_ipa": 8,
                    "end_index_ipa": 8,
                    "feedback": [
                        {
                            "id": 183,
                            "language": "en",
                            "text": "Make sure you use the front of your tongue to stop the air for /n/. If you stop it with the back of your tongue instead, it will sound like a different nasal consonant: /ŋ/ (ng), as in 'thing.'",
                            "audio_link": "https://feedback.elsanow.co/4ccd99d31fc07db2ddbabc95947165a0b85e522cb956ea0f01c72abb59ff73d7_female.mp3"
                        }
                    ]
                },
                {
                    "start_index": 6,
                    "end_index": 6,
                    "text": "I",
                    "is_target": False,
                    "error_type": "ə - i",
                    "error_type_arpabet": "SCHWA - IY",
                    "error_class": "substitution",
                    "score_type": "error",
                    "trans": "ə",
                    "trans_arpabet": "SCHWA",
                    "nativeness_score": 0,
                    "nativeness_score_user": 0,
                    "start_time": 1.3,
                    "end_time": 1.35,
                    "start_index_ipa": 9,
                    "end_index_ipa": 9,
                    "feedback": [
                        {
                            "id": 15,
                            "language": "en",
                            "text": "Make sure you don't get distracted by the spelling and use a different vowel instead of this relaxed /ə/ (uh). This schwa can be spelled with many different letters.",
                            "audio_link": "https://feedback.elsanow.co/7799bd8518b43adbc5ba37a94e003af0f41444cde1f8b5eb929ae80435bf25ae_female.mp3"
                        }
                    ]
                },
                {
                    "start_index": 7,
                    "end_index": 7,
                    "text": "C",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "none",
                    "score_type": "normal",
                    "trans": "k",
                    "trans_arpabet": "K",
                    "nativeness_score": 0.98,
                    "nativeness_score_user": 0.98,
                    "start_time": 1.35,
                    "end_time": 1.56,
                    "start_index_ipa": 11,
                    "end_index_ipa": 11
                },
                {
                    "start_index": 8,
                    "end_index": 8,
                    "text": "A",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "none",
                    "score_type": "normal",
                    "trans": "eɪ",
                    "trans_arpabet": "EY",
                    "nativeness_score": 1,
                    "nativeness_score_user": 1,
                    "start_time": 1.56,
                    "end_time": 1.73,
                    "start_index_ipa": 12,
                    "end_index_ipa": 13
                },
                {
                    "start_index": 9,
                    "end_index": 9,
                    "text": "T",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "none",
                    "score_type": "normal",
                    "trans": "ʃ",
                    "trans_arpabet": "SH",
                    "nativeness_score": 0.94,
                    "nativeness_score_user": 0.94,
                    "start_time": 1.73,
                    "end_time": 1.89,
                    "start_index_ipa": 15,
                    "end_index_ipa": 15
                },
                {
                    "start_index": 10,
                    "end_index": 11,
                    "text": "IO",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "none",
                    "score_type": "normal",
                    "trans": "ə",
                    "trans_arpabet": "SCHWA",
                    "nativeness_score": 1,
                    "nativeness_score_user": 1,
                    "start_time": 1.89,
                    "end_time": 2.02,
                    "start_index_ipa": 16,
                    "end_index_ipa": 16
                },
                {
                    "start_index": 12,
                    "end_index": 12,
                    "text": "N",
                    "is_target": False,
                    "error_type": "normal",
                    "error_type_arpabet": "normal",
                    "error_class": "none",
                    "score_type": "normal",
                    "trans": "n",
                    "trans_arpabet": "N",
                    "nativeness_score": 0.98,
                    "nativeness_score_user": 0.98,
                    "start_time": 2.02,
                    "end_time": 2.26,
                    "start_index_ipa": 17,
                    "end_index_ipa": 17
                }
            ],
            "words": [
                {
                    "word": "COMMUNICATION",
                    "word_orig": "communication",
                    "start_index": 0,
                    "end_index": 12,
                    "start_time": 0.86,
                    "end_time": 2.26,
                    "trans_arpabet": "K AH0 M Y UW2 N AH0 K EY1 SH AH0 N",
                    "nativeness_score": 0.69,
                    "nativeness_score_user": 0.71,
                    "decoded": True,
                    "syllables": 5,
                    "alternative_transcriptions": [
                        "/kəˌmju.nəˈkeɪ.ʃən/"
                    ],
                    "has_alternative_transcriptions": False,
                    "alternative_transcription_tags": [
                        [
                            "oxford",
                            "merriam_webster",
                            "wiktionary",
                            "default"
                        ]
                    ],
                    "has_speech": True,
                    "score_type": "almost_correct",
                    "word_ipa": "/kəˌmju.nəˈkeɪ.ʃən/",
                    "stressed_syllable_index": 3,
                    "start_index_ipa": 1,
                    "feedback": [],
                    "is_stress_target": False
                }
            ],
            "word_stress_markers": [
                {
                    "start_index": 0,
                    "end_index": 1,
                    "word_score_type": "normal",
                    "word_start_index": 0,
                    "word_end_index": 12,
                    "score_type": "low",
                    "decision": "correct",
                    "nativeness_score": 1,
                    "nativeness_score_user": 1
                },
                {
                    "start_index": 2,
                    "end_index": 4,
                    "word_score_type": "normal",
                    "word_start_index": 0,
                    "word_end_index": 12,
                    "score_type": "low",
                    "decision": "correct",
                    "nativeness_score": 1,
                    "nativeness_score_user": 1
                },
                {
                    "start_index": 5,
                    "end_index": 6,
                    "word_score_type": "normal",
                    "word_start_index": 0,
                    "word_end_index": 12,
                    "score_type": "low",
                    "decision": "correct",
                    "nativeness_score": 1,
                    "nativeness_score_user": 1
                },
                {
                    "start_index": 7,
                    "end_index": 8,
                    "word_score_type": "normal",
                    "word_start_index": 0,
                    "word_end_index": 12,
                    "score_type": "high",
                    "decision": "correct",
                    "nativeness_score": 1,
                    "nativeness_score_user": 1
                },
                {
                    "start_index": 9,
                    "end_index": 12,
                    "word_score_type": "normal",
                    "word_start_index": 0,
                    "word_end_index": 12,
                    "score_type": "low",
                    "decision": "correct",
                    "nativeness_score": 1,
                    "nativeness_score_user": 1
                }
            ],
            "stream_finished": True,
            "stream_restarted": False,
            "missing_packet": 2,
            "num_lost_packets": 0,
            "returned_at": "2022-02-11 01:37:35 +0000",
            "initial_silence": True,
            "sentence": "communication",
            "sentence_id": 0,
            "sentence_ipa": "/kəˌmju.nəˈkeɪ.ʃən/",
            "total_time": 2.97,
            "has_speech": True,
            "sentence_decoded": True,
            "attempt_type": "RELEVANT",
            "feedback": [],
            "scoring_version": 2,
            "bootstrap_mode": False,
            "average_native_speaker_percentage": "",
            "external_id": "",
            "first_language": "",
            "module": "",
            "lesson": "",
            "lesson_id": -1,
            "exercise": -1,
            "id": -1,
            "exercise_type": "pronunciation_exercise",
            "stream_score_type": "almost_correct",
            "stream_score_type_user": "almost_correct",
            "nativeness_score_percentage": 69,
            "nativeness_score_percentage_user": 71,
            "nativeness_score_percentage_partial": 69,
            "snr": 23.38,
            "recording_quality": "ok",
            "word_stress_score_percentage": 100,
            "word_stress_score_count": 5
        }

    def get(self, request):
        data = self.get_data()
        return HttpResponse(json.dumps(data), content_type='application/json', status=200)

    def post(self, request):
        data = self.get_data()
        return HttpResponse(json.dumps(data), content_type='application/json', status=200)

